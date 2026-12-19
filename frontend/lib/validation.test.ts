// SDD-UT-SET-30 Create Test and Build persona form validation (web interface, Vitest)
// The same boundary values as SDD-UT-SET-01, -09 and -10 mark the same fields as the backend.
import { describe, expect, it } from "vitest";

import { translate } from "./i18n";
import { LIMITS, TRAITS } from "./limits";
import { charCount } from "./text";
import {
  allowedDomainRefusal,
  fixtureRefusal,
  validatePersona,
  validateTest,
  type PersonaValues,
  type TestValues,
} from "./validation";

const persona = (changes: Partial<PersonaValues> = {}): PersonaValues => ({
  name: "Careful Ayşe",
  openness: 40,
  conscientiousness: 85,
  extraversion: 30,
  agreeableness: 60,
  neuroticism: 65,
  age: 34,
  gender: "female",
  country: "TR",
  occupation: "Accountant",
  usualDevice: "laptop",
  techFamiliarity: "experienced",
  ...changes,
});

const test = (changes: Partial<TestValues> = {}): TestValues => ({
  name: "Sign-up flow",
  targetUrl: "https://myapp.com/signup",
  goal: "Create a new account with an email address",
  successCondition: "The page shows the message Welcome to your account",
  viewport: "desktop",
  checkpoints: [],
  personaIds: ["p1"],
  ...changes,
});

describe("SDD-UT-SET-30 Build persona (same values as SDD-UT-SET-01)", () => {
  it.each([
    ["A", []],
    ["A".repeat(40), []],
    ["", ["name"]],
    ["A".repeat(41), ["name"]],
  ])("name %#", (name, expected) => {
    expect(validatePersona(persona({ name }))).toEqual(expected);
  });

  it.each(TRAITS)("%s range and whole numbers", (trait) => {
    expect(validatePersona(persona({ [trait]: -1 }))).toEqual([trait]);
    expect(validatePersona(persona({ [trait]: 0 }))).toEqual([]);
    expect(validatePersona(persona({ [trait]: 100 }))).toEqual([]);
    expect(validatePersona(persona({ [trait]: 101 }))).toEqual([trait]);
    expect(validatePersona(persona({ [trait]: 50.5 }))).toEqual([trait]);
    expect(validatePersona(persona({ [trait]: "70" }))).toEqual([]);
  });

  it.each([
    [12, ["age"]],
    [13, []],
    [90, []],
    [91, ["age"]],
  ])("age %s", (age, expected) => {
    expect(validatePersona(persona({ age }))).toEqual(expected);
  });

  it("occupation 80 and 81 characters", () => {
    expect(validatePersona(persona({ occupation: "x".repeat(80) }))).toEqual([]);
    expect(validatePersona(persona({ occupation: "x".repeat(81) }))).toEqual(["occupation"]);
  });

  it("UC09-S03: every invalid field at once, in the backend order", () => {
    expect(validatePersona(persona({ name: "", openness: 120, age: 9 }))).toEqual(["name", "openness", "age"]);
  });

  it("country and enumerations (SDD-UT-SET-02)", () => {
    expect(validatePersona(persona({ country: "XX" }))).toEqual(["country"]);
    expect(validatePersona(persona({ usualDevice: "robot", techFamiliarity: "robot" }))).toEqual([
      "usualDevice",
      "techFamiliarity",
    ]);
  });
});

describe("SDD-UT-SET-30 Create Test (same values as SDD-UT-SET-09 and -10)", () => {
  it.each([
    ["A", []],
    ["A".repeat(80), []],
    ["A".repeat(81), ["name"]],
    ["", ["name"]],
  ])("name %#", (name, expected) => {
    expect(validateTest(test({ name }))).toEqual(expected);
  });

  it.each([
    [9, ["goal"]],
    [10, []],
    [500, []],
    [501, ["goal"]],
  ])("goal of %s characters", (n, expected) => {
    expect(validateTest(test({ goal: "g".repeat(n) }))).toEqual(expected);
  });

  it.each([
    [9, ["successCondition"]],
    [10, []],
    [300, []],
    [301, ["successCondition"]],
  ])("success condition of %s characters", (n, expected) => {
    expect(validateTest(test({ successCondition: "s".repeat(n) }))).toEqual(expected);
  });

  it("no persona", () => {
    expect(validateTest(test({ personaIds: [] }))).toEqual(["personas"]);
  });

  it.each(["https://myapp.com", "http://myapp.com/start", "https://sign-up-demo.lovable.app"])(
    "valid target URL %s",
    (targetUrl) => expect(validateTest(test({ targetUrl }))).toEqual([]),
  );

  it.each(["myapp.com", "/start", "ftp://myapp.com"])("invalid target URL %s", (targetUrl) => {
    expect(validateTest(test({ targetUrl }))).toEqual(["targetUrl"]);
  });

  it("UC07-S03: target URL and goal at once", () => {
    expect(validateTest(test({ targetUrl: "myapp.com", goal: "Sign up" }))).toEqual(["targetUrl", "goal"]);
  });
});

describe("SDD-UT-SET-30 counters at the maximum lengths", () => {
  it.each([
    [LIMITS.personaNameMax, "40 / 40"],
    [LIMITS.testNameMax, "80 / 80"],
    [LIMITS.goalMax, "500 / 500"],
  ])("max %s", (max, expected) => {
    const text = "ğ".repeat(max); // Turkish characters count once each (SDD-ST-SET-02)
    expect(translate("en", "common.counter", { n: charCount(text), max })).toBe(expected);
  });
});

describe("same refusals as the backend", () => {
  it("allowed domains (SDD-UT-SET-15)", () => {
    expect(allowedDomainRefusal("auth.example.com", "myapp.com", [])).toBeNull();
    expect(allowedDomainRefusal("https://auth.example.com/login", "myapp.com", [])).toBe(
      "host_has_scheme_port_or_path",
    );
    expect(allowedDomainRefusal("auth.example.com:8443", "myapp.com", [])).toBe("host_has_scheme_port_or_path");
    expect(allowedDomainRefusal("exa mple.com", "myapp.com", [])).toBe("invalid_host");
    expect(allowedDomainRefusal("-bad-.com", "myapp.com", [])).toBe("invalid_host");
  });

  it("fixture files (SDD-UT-SET-19)", () => {
    expect(fixtureRefusal("data.csv", 10_485_760, [])).toBeNull();
    expect(fixtureRefusal("video.mp4", 10_485_761, [])).toBe("file_too_large");
    expect(fixtureRefusal("SETUP.EXE", 1024, [])).toBe("executable_file");
    expect(fixtureRefusal("photo.png", 2000, ["a", "b", "c", "d", "e"])).toBe("fixture_limit");
  });
});
