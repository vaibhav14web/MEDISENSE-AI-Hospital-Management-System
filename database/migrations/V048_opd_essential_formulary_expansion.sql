-- =============================================================================
-- Migration: V048_opd_essential_formulary_expansion.sql
-- Description: Idempotent expansion of pharmacy.medications with 11 essential
--              Indian NLEM / WHO EML primary OPD medications for fever, cough,
--              common cold, acute diarrhea, and upper GI symptom management.
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

INSERT INTO pharmacy.medications (
    name, generic_name, brand_name, form, strength,
    manufacturer, description, is_active, atc_code, drug_class, max_daily_dose_mg
)
SELECT v.name, v.generic_name, v.brand_name, v.form, v.strength,
       v.manufacturer, v.description, TRUE, v.atc_code, v.drug_class, v.max_daily_dose_mg
FROM (
    VALUES
        (
            'Oral Rehydration Salts (ORS) 20.5g', 'Oral Rehydration Salts', 'Electral / WHO-ORS',
            'Powder Sachet', '20.5g', 'WHO-NLEM Generic',
            'WHO low-osmolarity Oral Rehydration Salts (245 mOsm/L) for prevention and treatment of dehydration in acute diarrhea.',
            'A07CA', 'ors', NULL::NUMERIC(10, 2)
        ),
        (
            'Cetirizine 10mg', 'Cetirizine', 'Cetzine / Okacet',
            'Tablet', '10mg', 'NLEM Generic',
            'Second-generation non-sedating H1-receptor antagonist for allergic rhinitis, rhinorrhea, and urticaria.',
            'R06AE07', 'antihistamine', 10.00::NUMERIC(10, 2)
        ),
        (
            'Levocetirizine 5mg', 'Levocetirizine', 'Levocet / Xyzal',
            'Tablet', '5mg', 'NLEM Generic',
            'Active R-enantiomer second-generation H1 antihistamine for allergic rhinitis and common cold rhinorrhea.',
            'R06AE09', 'antihistamine', 5.00::NUMERIC(10, 2)
        ),
        (
            'Chlorpheniramine Maleate 4mg', 'Chlorpheniramine Maleate', 'CPM / Piriton',
            'Tablet', '4mg', 'NLEM Generic',
            'First-generation H1 antihistamine for symptomatic relief of rhinitis, sneezing, and allergic reactions.',
            'R06AB04', 'antihistamine', 24.00::NUMERIC(10, 2)
        ),
        (
            'Dextromethorphan 10mg/5mL', 'Dextromethorphan Hydrobromide', 'Benadryl DR / TusQ-DX',
            'Syrup', '10mg/5mL', 'Standard OPD Generic',
            'Centrally acting antitussive for symptomatic relief of non-productive dry cough.',
            'R05DA09', 'antitussive', 120.00::NUMERIC(10, 2)
        ),
        (
            'Ambroxol 30mg', 'Ambroxol Hydrochloride', 'Mucolite / Ambrodil',
            'Tablet', '30mg', 'Standard OPD Generic',
            'Mucokinetic and mucolytic agent for productive cough with viscid sputum.',
            'R05CB06', 'mucolytic', 120.00::NUMERIC(10, 2)
        ),
        (
            'Guaifenesin 100mg/5mL', 'Guaifenesin', 'Mucinex / Tussin',
            'Syrup', '100mg/5mL', 'Standard OPD Generic',
            'Expectorant used to loosen bronchial secretions in productive cough.',
            'R05CA03', 'expectorant', 2400.00::NUMERIC(10, 2)
        ),
        (
            'Loperamide 2mg', 'Loperamide Hydrochloride', 'Eldoper / Imodium',
            'Capsule', '2mg', 'WHO-EML Generic',
            'Peripheral opioid-receptor agonist antimotility agent for acute non-dysenteric diarrhea in adults.',
            'A07DA03', 'antidiarrheal', 16.00::NUMERIC(10, 2)
        ),
        (
            'Pantoprazole 40mg', 'Pantoprazole Sodium', 'Pan-40 / Pantocid',
            'Tablet', '40mg', 'NLEM Generic',
            'Proton pump inhibitor for GERD, peptic ulcer disease, and acid-related gastritis.',
            'A02BC02', 'ppi', 80.00::NUMERIC(10, 2)
        ),
        (
            'Domperidone 10mg', 'Domperidone', 'Domstal / Vomistop',
            'Tablet', '10mg', 'NLEM Generic',
            'Peripheral dopamine D2-receptor antagonist antiemetic and prokinetic for nausea and vomiting.',
            'A03FA03', 'antiemetic', 30.00::NUMERIC(10, 2)
        ),
        (
            'Zinc Sulfate 20mg', 'Zinc Sulfate', 'Zinconia / Zincovit-DT',
            'Dispersible Tablet', '20mg', 'WHO-NLEM Generic',
            'WHO/ICMR recommended micronutrient adjunct to ORS in acute diarrhea.',
            'A12CB01', 'zinc_supplement', 40.00::NUMERIC(10, 2)
        )
) AS v(
    name, generic_name, brand_name, form, strength,
    manufacturer, description, atc_code, drug_class, max_daily_dose_mg
)
WHERE NOT EXISTS (
    SELECT 1
    FROM pharmacy.medications m
    WHERE LOWER(m.generic_name) = LOWER(v.generic_name)
      AND LOWER(m.strength) = LOWER(v.strength)
);

COMMIT;
