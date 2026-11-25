/**
 * TypeScript view of governance/dsl-schema.json (the UI subset the reference
 * generator renders). tests/meta/dsl-schema.spec.ts keeps the two in step:
 * if you extend the schema for a client, extend these types and
 * generateSpec.ts with it.
 */
export type DslActionStep =
  | { kind: "goto" }
  | {
      kind: "act";
      locatorKey: string;
      action: "fill" | "clear" | "pickDate" | "selectOption" | "check" | "uncheck" | "click";
      value?: string;
    }
  | {
      kind: "verify";
      locatorKey: string;
      action: "assertText" | "assertVisible" | "assertValue";
      expected?: string;
      exact?: boolean;
    };

export interface DslTestCase {
  /** Manual test case id (config/project.json testCaseSources.idPattern) - becomes the @tc:<id> tag. */
  testCaseId?: string;
  /** Also used as the generated test's title. */
  name: string;
  /** Appended to the describe block title, e.g. "@generated". */
  tag: string;
  /** Must name a Page Object class exported from src/pages/<pageObject>.ts. */
  pageObject: string;
  steps: DslActionStep[];
}
