export interface Department { id: string; code: string; name_vi: string; name_en: string; kind?: string; rooms: Room[] }
export interface Room { id: string; department_id: string; floor_id: string; code: string; name: string; room_type: string }
export interface PatientRecord { id: string; code: string; full_name: string; date_of_birth: string; phone: string; citizen_id: string; insurance_number: string }
export interface DiagnosticAttachment {
  id: string
  title: string
  mime_type: string
  size_bytes: number
}
export interface EncounterStudy {
  id: string
  code: string
  status: string
  diagnostic_order_item_id?: string | null
  modality?: string
  description?: string
  priority?: string
  performed_by_name?: string
  performed_at?: string | null
  report_version?: { id: string; number: number; status?: string; signed_at?: string | null; released_at?: string | null; content: string; signed_by_name?: string | null } | null
}
export interface PreviousEncounterDiagnostic {
  id: string
  service_code: string
  service_name: string
  category: string
  status: string
  received_by_name?: string
  verified_by_name?: string
  value: string
  unit: string
  reference_range: string
  flag: string
  notes: string
}
export interface PreviousEncounterStudy {
  id: string
  code: string
  status: string
  description: string
  performed_by_name?: string
  ai_positive_findings: string[]
  report_content: string
  report_signed_at?: string | null
  hermes_round1?: string
  hermes_round2?: string
}
export interface PreviousEncounterSummary {
  id: string
  code: string
  created_at?: string
  reason_for_visit: string
  status: string
  registered_by_name?: string
  attending_doctor_name?: string
  initial_symptoms?: string
  physical_examination?: string
  vital_signs?: string
  organ_system?: string
  final_diagnosis?: { code?: string; name?: string; notes?: string } | string | null
  medications?: string[]
  diagnostic_items?: PreviousEncounterDiagnostic[]
  studies?: PreviousEncounterStudy[]
}
export interface Encounter {
  id: string
  code: string
  created_at?: string
  patient_id: string
  patient_name?: string
  patient_code?: string
  patient_phone?: string
  registered_by_name?: string
  attending_doctor_name?: string
  claimed_at?: string | null
  reason_for_visit: string
  status: string
  priority: string
  department_id?: string
  department_name?: string | null
  room_id?: string
  room_code?: string | null
  room_name?: string | null
  ticket_number?: string | null
  ticket_status?: string | null
  initial_symptoms?: string
  symptom_duration?: string
  physical_examination?: string
  vital_signs?: string
  initial_notes?: string
  organ_system?: string
  patient?: PatientRecord
  tickets?: QueueTicket[]
  diagnostic_items?: Array<{
    id: string
    status: string
    received_by_name?: string
    received_at?: string | null
    verified_by_name?: string
    verified_at?: string | null
    service: Service
    result?: { value: string; unit: string; reference_range: string; flag: string; notes: string; entered_by_name?: string } | null
    attachments?: DiagnosticAttachment[]
  }>
  studies?: EncounterStudy[]
  diagnoses?: Array<{ id: string; code: string; name: string; notes: string }>
  prescription?: { id: string; created_at: string } | null
  prescription_items?: Array<{ id: string; medication: string; strength: string; dose: string; frequency: string; duration: string; quantity: number; form?: string; route?: string; instructions?: string; dispensed?: boolean }>
  care_instruction?: { activity_advice?: string; diet_advice?: string; follow_up?: string; warning_signs?: string; notes?: string } | null
  invoice?: { id: string; total: string; paid_amount: string; status: string; payment_method?: string; cashier_name?: string } | null
  admission?: { id: string; status: string; reason: string; requested_by_name?: string; admitted_by_name?: string; admitted_at?: string | null; guardian_name?: string; guardian_phone?: string; care_level?: string; expected_days?: number | null; admission_notes?: string } | null
  medical_history?: Array<{ description?: string; condition?: string; notes?: string }>
  current_medications?: Array<{ name: string; dose?: string; frequency?: string }>
  previous_encounters?: PreviousEncounterSummary[]
  events?: Array<{ id: string; from_state?: string | null; to_state?: string; from_status?: string | null; to_status?: string; actor_name?: string | null; reason?: string | null; note?: string | null; created_at: string }>
}
export interface QueueTicket { id: string; encounter_id: string; room_id: string; ticket_number: string; sequence_number: number; status: string; patient_name?: string; patient_age?: number; reason_for_visit?: string; encounter_code?: string; priority?: string; created_at?: string; transfer_reason?: string; queue_kind?: string }
export interface Service { id: string; code: string; name_vi: string; name_en: string; category: string; default_department_id?: string; default_room_id?: string; unit?: string; reference_range?: string; price: string }
export interface DiagnosticItem {
  id: string
  status: string
  received_by_name?: string
  received_at?: string | null
  verified_by_name?: string
  verified_at?: string | null
  encounter_code: string
  patient_name: string
  service: Service
  order: { encounter_id: string; ordered_by_name?: string }
  study?: { id: string; code: string; status: string; performed_by_name?: string } | null
  result?: { value: string; unit: string; reference_range: string; flag: string; notes: string; entered_by_name?: string } | null
}
export interface Invoice {
  id: string
  encounter_code: string
  patient_name: string
  total: string
  paid_amount: string
  outstanding_amount?: string
  status: string
  payment_method?: string
  payment_reference?: string
  payment_note?: string
  cashier_name?: string
  paid_at?: string | null
  items?: Array<{ id: string; description: string; quantity: number; unit_price: string; amount?: string }>
  location?: { room: string; room_id: string; ticket_number: string; ticket_id: string; ticket_status: string } | null
}
export interface Dispense {
  id: string
  encounter_code: string
  patient_name: string
  status: string
  pharmacist_name?: string
  dispensed_at?: string | null
  items: Array<{
    id: string
    medication: string
    strength: string
    dose: string
    frequency: string
    duration: string
    quantity: number
    instructions?: string
    dispensed: boolean
  }>
}
