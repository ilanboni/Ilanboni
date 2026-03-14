-- Seed: Zone di Milano e audience segments iniziali

-- Audience segments predefiniti per zone di pregio
INSERT INTO audience_segments (name, audience_type, zona, description, targeting_spec) VALUES
('Proprietari Boomer - Brera',        'proprietario_boomer', 'Brera',          'Proprietari 55-75 a Brera',        '{"age_min":55,"age_max":75,"geo":{"city":"Brera, MI"}}'),
('Proprietari Boomer - Centro',       'proprietario_boomer', 'Centro Storico', 'Proprietari 55-75 Centro Storico',  '{"age_min":55,"age_max":75,"geo":{"city":"Milano Centro"}}'),
('Proprietari Gen-X - Isola',         'proprietario_gen_x',  'Isola',          'Proprietari 40-55 a Isola',         '{"age_min":40,"age_max":55,"geo":{"city":"Isola, MI"}}'),
('Proprietari Gen-X - Città Studi',   'proprietario_gen_x',  'Città Studi',    'Proprietari 40-55 Città Studi',     '{"age_min":40,"age_max":55,"geo":{"city":"Città Studi, MI"}}'),
('Pensionandi - Corvetto',            'pensionandi',         'Corvetto',       'Prossimi pensionamento a Corvetto', '{"age_min":58,"age_max":70,"geo":{"city":"Corvetto, MI"}}'),
('Investitori Multi-Prop - Milano',   'investitori',         'Milano',         'Proprietari multi-immobile MI',     '{"age_min":35,"age_max":65,"behaviors":["real_estate_investor"]}')
ON CONFLICT DO NOTHING;
