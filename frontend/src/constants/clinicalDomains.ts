export interface ClinicalDomain {
    sn: number;
    code: string;
    name: string;
    subdomains: string[];
}

export const CLINICAL_DOMAINS: ClinicalDomain[] = [
    {
        sn: 1,
        code: 'IO',
        name: 'Interceptive Orthodontics',
        subdomains: [
            'Serial extraction (Se)',
            'Space maintainer (Sm)',
            'Space regaining (Sr)',
            'Anterior single tooth crossbite (Acb)',
            'Developing Class II (C2)',
            'Developing Class III (C3)',
            'First permanent molars extraction',
            'Miscellaneous (Iom)',
        ],
    },
    {
        sn: 2,
        code: 'TR',
        name: 'Trauma & Emergency',
        subdomains: [
            'Space infection (Si)',
            'Pain & abscess (Ab)',
            'Dentoalveolar trauma (Dt)',
            'Jaw bone fracture (Fr)',
            'Condylar fracture (Cf)',
        ],
    },
    {
        sn: 3,
        code: 'RE',
        name: 'Restorative',
        subdomains: [
            'Complete Rehabilitation',
            'SS crowns / aesthetic crowns',
            'PFM',
            'Onlays / inlays',
            'Any other',
        ],
    },
    {
        sn: 4,
        code: 'EN',
        name: 'Endodontics',
        subdomains: [
            'Anterior tooth immature apex',
            'Anterior tooth complete apex',
            'Posterior tooth immature apex',
            'Posterior tooth complete apex',
            'Pulpotomy',
            'Pulpectomy',
            'Any other',
        ],
    },
    {
        sn: 5,
        code: 'PP',
        name: 'Pediatric Prosthodontics',
        subdomains: [
            'Partial dentures',
            'Complete dentures',
            'Obturators',
            'Speech prosthesis',
            'Any other',
        ],
    },
    {
        sn: 6,
        code: 'PR',
        name: 'High Risk Preventive',
        subdomains: [],
    },
    {
        sn: 7,
        code: 'SG',
        name: 'Surgical',
        subdomains: [
            'Dentigerous cyst / radicular cyst',
            'Impaction',
            'Mucocele / soft tissue growth',
            'Frenectomies',
            'Gingivoplasty',
            'Decoronation',
            'Miscellaneous',
            'Cysts',
            'Tumors',
        ],
    },
    {
        sn: 8,
        code: 'GP',
        name: 'Gingival & Periodontal Diseases',
        subdomains: [
            'Primary herpetic gingivostomatitis',
            'Idiopathic gingival hyperplasia',
            'Drug-induced gingival hyperplasia',
            'Syndromic',
            'Miscellaneous',
        ],
    },
    {
        sn: 9,
        code: 'CW',
        name: 'CWSHCNS',
        subdomains: [
            'Autism',
            "Down's",
            'Cerebral palsy',
            'Intellectual disability',
            'Physical impairment',
            'Hearing & speech impairment',
            'Visual disability',
            'Epidermolysis bullosa',
            'Syndromic',
            'Any other',
        ],
    },
    {
        sn: 10,
        code: 'MD',
        name: 'Medically Compromised',
        subdomains: [
            'Hemophilia',
            'Congenital heart anomaly',
            'Diabetes',
            'Nephrotic syndrome',
            'Muscular dystrophy',
            'Epilepsy',
            'Eosinophilic granuloma',
            'Spina bifida',
            'Any other',
        ],
    },
    {
        sn: 11,
        code: 'GS',
        name: 'General Anesthesia / Sedation',
        subdomains: [
            'General anesthesia',
            'Deep sedation',
            'Conscious sedation',
        ],
    },
    {
        sn: 12,
        code: 'SC',
        name: 'Special Cases',
        subdomains: [
            'Amelogenesis imperfecta',
            'Dentinogenesis imperfecta',
            'Ectodermal dysplasia',
            'SIB',
            'TMJ disorders',
            'Root dysplasia',
            'Child abuse',
            'Natal / neonatal teeth',
        ],
    },
    {
        sn: 13,
        code: 'MH',
        name: 'MIH Cases',
        subdomains: [
            'Only molar involvement',
            'Molar & incisors',
            'Molar, incisor & DMH',
            'Molar & DMH',
        ],
    },
    {
        sn: 14,
        code: 'CP',
        name: 'Cleft Lip & Palate',
        subdomains: [],
    },
    {
        sn: 15,
        code: 'DA',
        name: 'Dental Anomalies',
        subdomains: [
            'Twinning',
            'Dens in dente',
            'Dilacerations',
            'Megadont',
            'Dens evaginatus',
            'Multirooted tooth',
            'Supernumerary teeth',
            'PEIR',
            'Any other',
        ],
    },
    {
        sn: 16,
        code: 'MISC',
        name: 'Miscellaneous',
        subdomains: [
            'Teething',
            'Bruxism',
            'Submerged teeth',
        ],
    },
];

export const DISEASE_OPTIONS: string[] = CLINICAL_DOMAINS.map((d) => d.name);

export const DOMAIN_CODE_BY_NAME: Record<string, string> = Object.fromEntries(
    CLINICAL_DOMAINS.map((d) => [d.name.toLowerCase(), d.code])
);

export function getDomainCode(domainName: string): string | undefined {
    return DOMAIN_CODE_BY_NAME[domainName.trim().toLowerCase()];
}

export function formatDomainLabel(domainName: string): string {
    const code = getDomainCode(domainName);
    return code ? `${code} · ${domainName}` : domainName;
}
