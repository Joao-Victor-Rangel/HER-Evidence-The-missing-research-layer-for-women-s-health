// Mirrors apps/api/app/models.py and app/enums.py field-for-field.
// Kept in sync by hand in this hackathon slice.

export type EvidenceStatus =
  | "PRESENT"
  | "ABSENT"
  | "NOT_REPORTED"
  | "UNAVAILABLE"
  | "UNCERTAIN";

export type SourceType = "CLINICAL_TRIALS_GOV" | "PUBMED" | "OPENFDA" | "OTHER";

export type StudyPhase =
  | "NA"
  | "EARLY_PHASE1"
  | "PHASE1"
  | "PHASE1_PHASE2"
  | "PHASE2"
  | "PHASE2_PHASE3"
  | "PHASE3"
  | "PHASE4"
  | "UNKNOWN";

export type ExtractorPass = "DETERMINISTIC" | "LLM" | "LLM_VERIFIED";

export type ConflictSeverity = "LOW" | "MEDIUM" | "HIGH";

export interface EvidenceSpan {
  field: string;
  quote: string;
  source_url: string;
  source_id: string;
  section: string;
  start_offset: number | null;
  end_offset: number | null;
  retrieved_at: string;
}

export interface EvidenceField {
  status: EvidenceStatus;
  normalized_value: string | null;
  confidence: number;
  evidence_spans: EvidenceSpan[];
  notes: string | null;
}

export interface StudyEvidence {
  study_id: string;
  source_type: SourceType;
  source_url: string;
  title: string;
  condition: string[];
  intervention: string[];
  study_phase: StudyPhase;
  enrollment_total: number | null;
  female_count: number | null;
  female_share: number | null;

  sex_disaggregated_outcomes: EvidenceField;
  sex_disaggregated_adverse_events: EvidenceField;
  menstrual_phase_reported: EvidenceField;
  contraceptive_use_reported: EvidenceField;
  menopause_reported: EvidenceField;
  pregnancy_reported: EvidenceField;
  lactation_reported: EvidenceField;
  hormone_therapy_reported: EvidenceField;

  extraction_confidence: number;
  document_coverage: number;
  conflict_flags: string[];
  reviewed_by_human: boolean;
  retrieved_at: string;
  score_version: string;
  extractor_pass: ExtractorPass;
  extractor_version: string;
}

export interface DimensionScore {
  dimension: string;
  label: string;
  max_points: number;
  points: number;
  explanation: string;
  contributing_fields: string[];
}

export interface ScoreResult {
  study_id: string;
  total_score: number | null;
  score_label: string;
  insufficient_coverage: boolean;
  dimensions: DimensionScore[];
  document_coverage: number;
  extraction_confidence: number;
  score_version: string;
  disclaimer: string;
}
