"use client";

import { useLayoutEffect, useState } from "react";

/** A key that makes a form start fresh each time its page is opened again.
 *
 * With cacheComponents (next.config.ts), Next.js does not close a page when the user leaves it:
 * it hides the page with React's Activity and keeps its state, so a form would still show what
 * was typed the last time. The cleanup below runs when the page is hidden and changes the key,
 * so the form is built again, empty or with the saved values, the next time the page is shown. */
export function useFreshFormKey(): number {
  const [key, setKey] = useState(0);
  useLayoutEffect(() => () => setKey((k) => k + 1), []);
  return key;
}
