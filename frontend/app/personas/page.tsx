import { Suspense } from "react";

import { PersonaLibraryPage } from "@/features/personas/PersonaLibraryPage";

export default function Page() {
  return (
    <Suspense>
      <PersonaLibraryPage />
    </Suspense>
  );
}
