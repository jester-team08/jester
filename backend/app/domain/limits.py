"""Every limit of the First Increment, written once for the backend (plan rule 5).

The frontend has the same values in frontend/lib/limits.ts; SDD-UT-SET-30 checks that both
sides reject the same values.
"""

PERSONA_NAME_MAX = 40  # SRS-FR-SET-23
TRAIT_MIN, TRAIT_MAX = 0, 100  # SRS-FR-SET-23
AGE_MIN, AGE_MAX = 13, 90  # SRS-FR-SET-25
OCCUPATION_MAX = 80  # SRS-FR-SET-25

TEST_NAME_MAX = 80  # SRS-FR-SET-01
GOAL_MIN, GOAL_MAX = 10, 500  # SRS-FR-SET-11
SUCCESS_MIN, SUCCESS_MAX = 10, 300  # SRS-FR-SET-12
CHECKPOINT_MAX_LENGTH = 200  # SRS-FR-SET-13
MAX_CHECKPOINTS = 5  # SRS-FR-SET-01
MAX_PERSONAS_PER_TEST = 10  # SRS-FR-PLT-28

USERNAME_MAX = 255  # Table 15
HOST_MAX = 253  # Table 13

MAX_FIXTURE_FILES = 5  # SRS-FR-SET-42
MAX_FIXTURE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB, SRS-FR-SET-42
FILE_NAME_MAX = 255  # Table 16
BLOCKED_EXTENSIONS = (".exe", ".msi", ".bat", ".cmd", ".sh", ".apk", ".dmg", ".app")  # SET-43

# Random personas (SRS-FR-SET-21)
OCEAN_MEAN, OCEAN_SD = 50, 20
MIN_TRAIT_DIFFERENCE, MIN_DIFFERENT_TRAITS = 25, 2
WORKING_AGE_MIN = 18  # a random persona gets a job only from this age

# Credits per run (SRS-FR-PLT-26): 1, plus 1 for video and 1 for extra coverage
CREDITS_PER_RUN, EXTRA_COVERAGE_CREDITS, VIDEO_CREDITS = 1, 1, 1

TARGET_CHECK_TIMEOUT_SECONDS = 30  # SRS-FR-SET-08
