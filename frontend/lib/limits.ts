// Every limit of the First Increment, written once for the web interface (plan rule 5).
// The backend has the same values in backend/app/domain/limits.py; SDD-UT-SET-30 checks that
// both sides reject the same values.
export const LIMITS = {
  personaNameMax: 40, // SRS-FR-SET-23
  traitMin: 0,
  traitMax: 100,
  ageMin: 13, // SRS-FR-SET-25
  ageMax: 90,
  occupationMax: 80,
  testNameMax: 80, // SRS-FR-SET-01
  goalMin: 10, // SRS-FR-SET-11
  goalMax: 500,
  successMin: 10, // SRS-FR-SET-12
  successMax: 300,
  checkpointMax: 200, // SRS-FR-SET-13
  checkpointsPerTest: 5,
  personasPerTest: 10, // SRS-FR-PLT-28
  fixtureFilesPerTest: 5, // SRS-FR-SET-42
  fixtureMaxBytes: 10 * 1024 * 1024,
  blockedExtensions: [".exe", ".msi", ".bat", ".cmd", ".sh", ".apk", ".dmg", ".app"], // SET-43
  creditsPerRun: 1, // SRS-FR-PLT-26
  extraCoverageCredits: 1,
  videoCredits: 1,
} as const;

export const TRAITS = [
  "openness",
  "conscientiousness",
  "extraversion",
  "agreeableness",
  "neuroticism",
] as const;
export type Trait = (typeof TRAITS)[number];
