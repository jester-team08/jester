# First Increment: implementation notes

Decisions taken while building SRS-UC-05, 07, 08, 09, 10 and 27 that the SDD leaves open, and
the places where the code differs from the plan of 15 December. Each one can be changed.

## Matches the SDD
- Classes and operations of SDD Figures 18-20 (snake_case in Python), the 13 tables of SDD
  Tables 2-5 and 8-16 with their CHECK constraints, and the triggers for 10 personas per test
  and 5 fixture files per test.
- 31 backend unit tests (SDD-UT-*), SDD-UT-SET-30 in Vitest, 12 integration tests (SDD-IT-*),
  and Playwright flows for the 33 acceptance tests plus SDD-ST-SET-01, ST-POR-01 and ST-CON-01.

## Small additions
- `FileStorage.copy()`: Duplicate copies the fixture files, so two tests never share a stored
  object (SDD-IT-SET-05 "copies of the child rows"). The SDD interface has only put/delete.
- `TestDefinition` also carries `checkpoints` and `personaIds`, as the pseudocode of
  TestService.createTest() already uses them.
- `PersonaService.save_to_library()` and `PersonaService.get_using_tests()` wrap the domain
  operations for the API.
- A generated persona for a test that is not saved yet is stored with `library_id = NULL`
  (Table 10 allows it). Unused ones older than a day are removed on the next generation.
- `TRUSTED_TARGET_HOSTS`: hosts that the target URL check may reach although they resolve to a
  private address. Locally this is the test web server in Docker (`test-server`). On staging
  it stays empty, so local and private addresses are refused as the SDD pseudocode says.
- `FAULT_ENDPOINT` (staging only) makes one endpoint fail, for SDD-ST-ERR-01.

## Different from the plan of 15 December
- Texts: a small i18n helper (`frontend/lib/i18n.tsx`) with `messages/en|tr/*.json` instead of
  next-intl, and plain React state with shared validators instead of react-hook-form + zod.
  The behaviour (English default, Turkish switch, every text in both files) is the same.
- UI kit: hand-written Tailwind components in `frontend/components/ui.tsx` styled after the
  Figma prototype, instead of shadcn/ui.
- No MSW mocks: the frontend was built against the real API.
- The Demo menu, the workspace switcher and the language switch are in the left menu.
- Create Test also has Advanced settings: credentials, settings, allowed domains and fixture
  files entered before the first save are saved right after the test is created.

## To check with the team
- The scores of the summer profiles (Methodical Meltem, Impulsive Ahmet, Calm Ahmet) in
  `backend/app/seed/demo.py` are placeholders; replace them with the summer values x 100.
- Playwright runs here only in Chromium; Firefox and WebKit need
  `pnpm exec playwright install --with-deps` on a machine that can download the browsers.
