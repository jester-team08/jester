"use client";

import { ApiError } from "./api/client";
import { useI18n } from "./i18n";

/** A plain-language message for a failed request, with the reference number of an internal
 * error and no technical details (SRS-NFR-ERR-01). */
export function useErrorText(): (error: unknown) => string {
  const { t } = useI18n();
  return (error: unknown) => {
    if (error instanceof ApiError) {
      if (error.body.error === "internal") return t("common.errors.internal", { ref: error.body.referenceId });
      if (error.body.error === "network") return t("common.errors.network");
      if (error.body.error === "not_found") return t("common.errors.notFound");
    }
    return t("common.errors.unknown");
  };
}
