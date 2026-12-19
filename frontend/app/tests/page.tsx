import { Suspense } from "react";

import { TestsPage } from "@/features/tests/TestsPage";

export default function Page() {
  return (
    <Suspense>
      <TestsPage />
    </Suspense>
  );
}
