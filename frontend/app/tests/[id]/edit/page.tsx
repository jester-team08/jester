import { Suspense } from "react";

import { EditTestPage } from "@/features/tests/TestEditor";

export default function Page() {
  return (
    <Suspense>
      <EditTestPage />
    </Suspense>
  );
}
