CREATE VECTOR INDEX service_case_embedding IF NOT EXISTS
FOR (n:ServiceCase) ON (n.embedding)
OPTIONS { indexConfig: {
  `vector.dimensions`: 384,
  `vector.similarity_function`: 'cosine'
} };
