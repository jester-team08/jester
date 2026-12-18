import { Suspense } from "react";

import { CreateTestPage } from "@/features/tests/TestEditor";

export default function Page() {
  return (
    <Suspense>
      <CreateTestPage />
    </Suspense>
  );
}
