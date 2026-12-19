CREATE FULLTEXT INDEX kb_text IF NOT EXISTS
FOR (n:Symptom|Cause|Component|DtcCode)
ON EACH [n.nameEn, n.nameSr, n.titleEn, n.titleSr, n.descriptionEn, n.descriptionSr, n.code]
OPTIONS { indexConfig: { `fulltext.analyzer`: 'standard-folding' } };
