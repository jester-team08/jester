// Form validation of the Create Test and Build persona screens. It mirrors Persona.validate()
// and Test.validate() of the backend: the same values mark the same fields (SDD-UT-SET-30).
// The backend checks again; these checks only let the form mark the fields without a request.
import { COUNTRY_CODES } from "./countries";
import { LIMITS, TRAITS } from "./limits";
import { charCount } from "./text";

export type PersonaValues = {
  name: string;
  openness: number | string;
  conscientiousness: number | string;
  extraversion: number | string;
  agreeableness: number | string;
  neuroticism: number | string;
  age: number | string;
  gender: string;
  country: string;
  occupation: string;
  usualDevice: string;
  techFamiliarity: string;
};

export type TestValues = {
  name: string;
  targetUrl: string;
  goal: string;
  successCondition: string;
  viewport: string;
  checkpoints: string[];
  personaIds: string[];
};

const GENDERS = ["female", "male", "non_binary", "prefer_not_to_say"];
const DEVICES = ["phone", "tablet", "laptop", "desktop"];
const TECH = ["tech_native", "experienced", "inexperienced"];
const VIEWPORTS = ["mobile", "tablet", "desktop"];

export function toWholeNumber(value: number | string): number | null {
  if (typeof value === "number") return Number.isInteger(value) ? value : null;
  const text = value.trim();
  if (!/^-?\d+$/.test(text)) return null;
  return Number(text);
}

function inRange(value: number | string, min: number, max: number): boolean {
  const n = toWholeNumber(value);
  return n !== null && n >= min && n <= max;
}

function textBetween(value: string, min: number, max: number): boolean {
  return charCount(value.trim()) >= min && charCount(value) <= max;
}

/** Names of the invalid fields, in the order of Persona.validate(). */
export function validatePersona(v: PersonaValues): string[] {
  const errors: string[] = [];
  if (!v.name.trim() || charCount(v.name) > LIMITS.personaNameMax) errors.push("name");
  for (const trait of TRAITS) {
    if (!inRange(v[trait], LIMITS.traitMin, LIMITS.traitMax)) errors.push(trait);
  }
  if (!inRange(v.age, LIMITS.ageMin, LIMITS.ageMax)) errors.push("age");
  if (!GENDERS.includes(v.gender)) errors.push("gender");
  if (!COUNTRY_CODES.includes(v.country)) errors.push("country");
  if (!v.occupation.trim() || charCount(v.occupation) > LIMITS.occupationMax)
    errors.push("occupation");
  if (!DEVICES.includes(v.usualDevice)) errors.push("usualDevice");
  if (!TECH.includes(v.techFamiliarity)) errors.push("techFamiliarity");
  return errors;
}

export function isAbsoluteHttpUrl(value: string): boolean {
  if (!value || /\s/.test(value)) return false;
  try {
    const url = new URL(value);
    return (url.protocol === "http:" || url.protocol === "https:") && url.hostname !== "";
  } catch {
    return false;
  }
}

/** Names of the invalid fields, in the order of Test.validate(). */
export function validateTest(v: TestValues): string[] {
  const errors: string[] = [];
  if (!v.name.trim() || charCount(v.name) > LIMITS.testNameMax) errors.push("name");
  if (!isAbsoluteHttpUrl(v.targetUrl.trim())) errors.push("targetUrl");
  if (!textBetween(v.goal, LIMITS.goalMin, LIMITS.goalMax)) errors.push("goal");
  if (!textBetween(v.successCondition, LIMITS.successMin, LIMITS.successMax))
    errors.push("successCondition");
  if (!VIEWPORTS.includes(v.viewport)) errors.push("viewport");
  if (
    v.checkpoints.length > LIMITS.checkpointsPerTest ||
    v.checkpoints.some((c) => !textBetween(c, 1, LIMITS.checkpointMax))
  )
    errors.push("checkpoints");
  if (v.personaIds.length < 1 || v.personaIds.length > LIMITS.personasPerTest)
    errors.push("personas");
  return errors;
}

export function fixtureRefusal(name: string, size: number, current: string[]): string | null {
  const lower = name.toLowerCase();
  if (LIMITS.blockedExtensions.some((ext) => lower.endsWith(ext))) return "executable_file";
  if (size > LIMITS.fixtureMaxBytes) return "file_too_large";
  if (size < 1) return "empty_file";
  if (current.includes(name)) return "duplicate_file_name";
  if (current.length >= LIMITS.fixtureFilesPerTest) return "fixture_limit";
  return null;
}

const LABEL = /^(?!-)[a-z0-9-]{1,63}(?<!-)$/;

function isValidHostName(host: string): boolean {
  if (!host || host.length > 253 || host.endsWith(".")) return false;
  const labels = host.split(".");
  if (labels.length < 2 || !labels.every((l) => LABEL.test(l))) return false;
  return !/^\d+$/.test(labels[labels.length - 1]);
}

/** The domain of the target URL, always allowed (SRS-FR-SET-35); "www." is dropped. */
export function targetDomain(url: string): string | null {
  try {
    const host = new URL(url).hostname.toLowerCase();
    return host.startsWith("www.") && host.split(".").length >= 3 ? host.slice(4) : host;
  } catch {
    return null;
  }
}

/** Same rules as Test.addAllowedDomain() (SRS-FR-SET-37); null when the domain can be added. */
export function allowedDomainRefusal(raw: string, target: string | null, current: string[]): string | null {
  const text = raw.trim().toLowerCase();
  if (/:\/\/|[/:?#]/.test(text)) return "host_has_scheme_port_or_path";
  if (!isValidHostName(text)) return "invalid_host";
  if (text === target || current.includes(text)) return "already_allowed";
  return null;
}
