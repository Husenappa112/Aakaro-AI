export type User = { id: string; email: string; full_name: string; roles: string[] };
export type Notice = { purpose: string; version: string; required: boolean; title: string; text: string };
export type ConsentStatus = { purpose: string; granted: boolean; required: boolean; current_version: string };
export type CaseImage = { id: string; modality: string; original_filename: string; quality_status: string; quality_notes: string | null };
export type CaseInfo = {
  id: string; case_ref: string; status: string; images: CaseImage[]; result_available: boolean; failure_code: string | null;
};
export type Item = { text: string; providers_agreeing: number };
export type Result = {
  case_ref: string; outcome: "ok" | "insufficient_quality"; is_mock: boolean; mock_notice: string | null;
  observations: Item[]; considerations: Item[]; limitations: string[]; next_steps: string[];
  urgency: "none" | "routine" | "urgent"; escalation_message: string | null;
  providers: { provider: string; model_version: string }[]; processed_at: string; disclaimer: string;
};
export type Offer = { available: boolean; amount_minor: number | null; currency: string | null; unit: string | null; response_time_text: string | null };
export type Checkout = { payment_id: string; provider: string; order_id: string | null; amount_minor: number; currency: string; status: string; client_payload: { sandbox?: boolean } };
export type PaidCase = { id: string; case_ref: string; status: string; payment_status: string | null; images: CaseImage[] };
