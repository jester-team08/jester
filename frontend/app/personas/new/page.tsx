import { Suspense } from "react";

import { NewPersonaPage } from "@/features/personas/PersonaFormPage";

export default function Page() {
  return (
    <Suspense>
      <NewPersonaPage />
    </Suspense>
  );
}
