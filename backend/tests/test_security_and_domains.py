import hashlib
import io
import os
import struct
import zlib

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
from pydantic import ValidationError

from app.config import Settings
from app.constants import CLINICAL_DOMAINS
from app.models.patient import Patient
from app.storage.file_storage import CHUNK_SIZE, VAULT_MAGIC_V1, _chunk_nonce, file_storage
from seeds.seed_data import seed_database


def _make_large_png(payload_bytes: int = 2_600_000) -> bytes:
    sig = b"\x89PNG\r\n\x1a\n"

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + ctype + data + struct.pack("!I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = _chunk(b"IHDR", struct.pack("!IIBBBBB", 16, 16, 8, 0, 0, 0, 0))
    idat = _chunk(b"IDAT", zlib.compress(b"\x00" + b"\x7f" * 16 * 16))
    pad = _chunk(b"tEXt", b"Comment\x00" + (b"PGI_TRUNC_TEST_" * (payload_bytes // 15 + 1)))
    iend = _chunk(b"IEND", b"")
    return sig + ihdr + idat + pad + iend


def test_seed_database_is_non_destructive_when_data_exists(db_session):
    """seed_database(force=False) must never wipe existing patients or vault files."""
    existing_count = db_session.query(Patient).count()
    assert existing_count >= 16

    sentinel = file_storage.vault_dir / "keep_me.enc"
    sentinel.write_bytes(b"PGIV2_SENTINEL")
    try:
        ran = seed_database(db=db_session, force=False)
        assert ran is False
        assert db_session.query(Patient).count() == existing_count
        assert sentinel.exists()
    finally:
        sentinel.unlink(missing_ok=True)


def test_jwt_secret_rejects_insecure_defaults_in_production():
    """Production environment must refuse missing, short, or publicly known JWT secrets."""
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", JWT_SECRET_KEY="", JWT_REFRESH_SECRET_KEY="")

    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="pgi-dental-insecure-secret-key-change-in-prod-token-98472918",
            JWT_REFRESH_SECRET_KEY="pgi-dental-insecure-refresh-key-change-in-prod-91823719",
        )

    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY="super_secure_production_jwt_secret_key_change_me_immediately_987654321",
            JWT_REFRESH_SECRET_KEY="super_secure_production_refresh_token_secret_key_change_me_123456789",
        )

    # Distinct high-entropy keys work, including via JWT_SECRET alias
    valid = Settings(
        ENVIRONMENT="production",
        JWT_SECRET="a_very_strong_random_secret_key_for_access_tokens_0123456789_abcdef",
        JWT_REFRESH_SECRET="another_strong_random_secret_key_for_refresh_tokens_9876543210_fedcba",
    )
    assert len(valid.JWT_SECRET_KEY) >= 32
    assert valid.JWT_SECRET_KEY != valid.JWT_REFRESH_SECRET_KEY

    # Dev mode auto-generates random keys rather than using hardcoded repo constants
    dev = Settings(ENVIRONMENT="development")
    assert len(dev.JWT_SECRET_KEY) >= 32
    assert dev.JWT_SECRET_KEY != "pgi-dental-insecure-secret-key-change-in-prod-token-98472918"


def test_truncated_encrypted_file_is_rejected_not_silently_decrypted(client, doctor_token):
    """Cutting a 3 MB encrypted file down to 1 MB (exact chunk boundary) must fail loudly."""
    headers_doc = {"Authorization": f"Bearer {doctor_token}"}
    large_png = _make_large_png(2_600_000)
    assert len(large_png) > 2 * CHUNK_SIZE

    up_res = client.post(
        "/api/v1/documents/upload",
        data={"patient_id": "1", "document_type": "cbct", "title": "3MB Scan"},
        files={"file": ("scan_3mb.png", io.BytesIO(large_png), "image/png")},
        headers=headers_doc,
    )
    assert up_res.status_code == 201, up_res.text
    doc_data = up_res.json()
    disk_path = file_storage._resolve_key_path(doc_data["storage_key"])
    original_bytes = disk_path.read_bytes()

    # Locate exact end of chunk 0 (5 magic + 12 nonce + 32 hdr = 49, then 4B len + ct)
    chunk0_len = int.from_bytes(original_bytes[49:53], "big")
    chunk0_end = 49 + 4 + chunk0_len
    assert chunk0_end < len(original_bytes)

    # Truncate right on chunk 0 boundary (leaves a syntactically valid 1 MB chunk 0 only)
    disk_path.write_bytes(original_bytes[:chunk0_end])

    # Both HTTP download and direct vault read must fail with an error, NOT return 1 MB
    dl_res = client.get(f"/api/v1/documents/{doc_data['id']}/download", headers=headers_doc)
    assert dl_res.status_code == 500
    assert dl_res.json()["error"]["code"] == "CORRUPTED_VAULT_FILE"

    with pytest.raises(HTTPException) as exc_info:
        file_storage.read_decrypted_bytes(doc_data["storage_key"])
    assert exc_info.value.status_code == 500


def test_legacy_pgiv1_truncation_detected_via_expected_size():
    """Even legacy PGIV1 files truncated at a chunk boundary fail when expected_size is verified."""
    storage_key = "1/legacy_trunc_test.enc"
    dest = file_storage._resolve_key_path(storage_key)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        raw = b"A" * (CHUNK_SIZE + 50_000)
        base_nonce = os.urandom(12)
        aesgcm = AESGCM(file_storage._key)

        with open(dest, "wb") as f:
            f.write(VAULT_MAGIC_V1)
            f.write(base_nonce)
            for idx, off in enumerate((0, CHUNK_SIZE)):
                chunk = raw[off : off + CHUNK_SIZE]
                ct = aesgcm.encrypt(_chunk_nonce(base_nonce, idx), chunk, idx.to_bytes(8, "big"))
                f.write(len(ct).to_bytes(4, "big"))
                f.write(ct)

        # Verify full legacy file works
        assert file_storage.read_decrypted_bytes(
            storage_key,
            expected_size=len(raw),
            expected_sha256=hashlib.sha256(raw).hexdigest(),
        ) == raw

        # Truncate to chunk 0 only
        full_bytes = dest.read_bytes()
        c0_len = int.from_bytes(full_bytes[17:21], "big")
        dest.write_bytes(full_bytes[: 17 + 4 + c0_len])

        with pytest.raises(HTTPException):
            file_storage.read_decrypted_bytes(storage_key, expected_size=len(raw))
    finally:
        dest.unlink(missing_ok=True)


def test_clinical_domains_endpoint_and_catalog(client, doctor_token):
    headers_doc = {"Authorization": f"Bearer {doctor_token}"}
    res = client.get("/api/v1/patients/domains", headers=headers_doc)
    assert res.status_code == 200
    domains = res.json()
    assert len(domains) == 16
    assert len(CLINICAL_DOMAINS) == 16
    codes = [d["code"] for d in domains]
    assert codes == [
        "IO", "TR", "RE", "EN", "PP", "PR", "SG", "GP",
        "CW", "MD", "GS", "SC", "MH", "CP", "DA", "MISC",
    ]

    # Filter patients by domain code CW (CWSHCNS) -> should match Riya Chopra
    cw_res = client.get("/api/v1/patients?categories=CW", headers=headers_doc)
    assert cw_res.status_code == 200
    assert any(p["first_name"] == "Riya" for p in cw_res.json()["items"])
