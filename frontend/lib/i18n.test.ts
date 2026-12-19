// SDD-ST-CON-01 support: every English text has a Turkish text with the same placeholders.
import { describe, expect, it } from "vitest";

import enCommon from "@/messages/en/common.json";
import enPersonas from "@/messages/en/personas.json";
import enTests from "@/messages/en/tests.json";
import trCommon from "@/messages/tr/common.json";
import trPersonas from "@/messages/tr/personas.json";
import trTests from "@/messages/tr/tests.json";

type Tree = { [key: string]: string | Tree };

function flatten(tree: Tree, prefix = ""): Record<string, string> {
  return Object.entries(tree).reduce<Record<string, string>>((out, [k, v]) => {
    if (typeof v === "string") out[prefix + k] = v;
    else Object.assign(out, flatten(v, `${prefix}${k}.`));
    return out;
  }, {});
}

const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe.each([
  ["common", enCommon, trCommon],
  ["personas", enPersonas, trPersonas],
  ["tests", enTests, trTests],
])("%s texts", (_, en, tr) => {
  const enFlat = flatten(en as Tree);
  const trFlat = flatten(tr as Tree);
  it("has the same keys in English and Turkish", () => {
    expect(Object.keys(trFlat).sort()).toEqual(Object.keys(enFlat).sort());
  });
  it("keeps the placeholders", () => {
    for (const key of Object.keys(enFlat)) expect(placeholders(trFlat[key]), key).toEqual(placeholders(enFlat[key]));
  });
});
