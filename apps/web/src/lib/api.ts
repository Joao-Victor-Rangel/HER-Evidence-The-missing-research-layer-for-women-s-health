import type { ScoreResult, StudyEvidence } from "../types/evidence";

export interface StudyWithScore {
  study: StudyEvidence;
  score: ScoreResult;
}

export interface SearchResponse {
  results: StudyWithScore[];
  total: number;
  limit: number;
  offset: number;
  query: Record<string, string | null>;
}

export interface DimensionAggregate {
  dimension: string;
  label: string;
  avg_points: number;
  max_points: number;
  avg_completeness_pct: number;
  present_count: number;
  not_reported_count: number;
  unavailable_count: number;
  study_count: number;
}

export interface EntitySummary {
  entity_type: string;
  entity_name: string;
  study_count: number;
  avg_score: number | null;
  insufficient_coverage_count: number;
  dimensions: DimensionAggregate[];
  study_ids: string[];
  disclaimer: string;
}

export interface GapCell {
  condition: string;
  dimension: string;
  label: string;
  avg_completeness_pct: number;
  study_count: number;
}

export interface GapMapResponse {
  cells: GapCell[];
  conditions: string[];
  dimensions: string[];
  disclaimer: string;
}

export interface Methodology {
  mission: string;
  disclaimer: string;
  score_version: string;
  dimensions: { key: string; label: string; max_points: number }[];
  dimension_max_total: number;
  evidence_states: Record<string, string>;
  pipeline: string[];
  sources: string[];
  limitations: string[];
}

export interface ApiError {
  error: string;
  detail: unknown;
}

class ApiRequestError extends Error {
  status: number;
  body: ApiError | null;
  constructor(status: number, body: ApiError | null) {
    super(body?.detail ? String(body.detail) : `Request failed with status ${status}`);
    this.status = status;
    this.body = body;
  }
}

async function request<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) {
    let body: ApiError | null = null;
    try {
      body = await res.json();
    } catch {
      body = null;
    }
    throw new ApiRequestError(res.status, body);
  }
  return res.json() as Promise<T>;
}

export { ApiRequestError };

export function search(params: { q?: string; condition?: string; limit?: number; offset?: number }) {
  const usp = new URLSearchParams();
  if (params.q) usp.set("q", params.q);
  if (params.condition) usp.set("condition", params.condition);
  usp.set("limit", String(params.limit ?? 20));
  usp.set("offset", String(params.offset ?? 0));
  return request<SearchResponse>(`/api/search?${usp.toString()}`);
}

export function getStudy(studyId: string) {
  return request<StudyWithScore>(`/api/studies/${encodeURIComponent(studyId)}`);
}

export function getEntitySummary(entityType: "condition" | "intervention", entityName: string) {
  return request<EntitySummary>(`/api/entities/${entityType}/${encodeURIComponent(entityName)}/summary`);
}

export function getGaps(params: { condition?: string; dimension?: string } = {}) {
  const usp = new URLSearchParams();
  if (params.condition) usp.set("condition", params.condition);
  if (params.dimension) usp.set("dimension", params.dimension);
  return request<GapMapResponse>(`/api/gaps?${usp.toString()}`);
}

export function getMethodology() {
  return request<Methodology>(`/api/methodology`);
}

export function getBenchmarkMetrics() {
  return request<Record<string, unknown>>(`/api/benchmark/metrics`);
}

export function getHealth() {
  return request<{ status: string; snapshot_studies_loaded: number; score_version: string }>(`/health`);
}
