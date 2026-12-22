/** Worksheet position starts at 1 and includes hidden sheets. */
export interface Finding {
  sheet: number;
  kind: "sheet" | "columns" | "row" | "note";
  /** Sheet visibility, column range, row number or classic note address. */
  location: string;
}
export interface Report {
  sheets: number;
  findings: Finding[];
}
/** Browser only. Rejects incomplete and unsupported inspections. */
export function inspect(bytes: ArrayBuffer): Promise<Report>;
