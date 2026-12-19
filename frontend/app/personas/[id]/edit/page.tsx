import { Suspense } from "react";

import { EditPersonaPage } from "@/features/personas/PersonaFormPage";

export default function Page() {
  return (
    <Suspense>
      <EditPersonaPage />
    </Suspense>
  );
}
