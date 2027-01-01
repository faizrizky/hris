// Pasangan layar mobile -> entri menu web (DocType di sidebar desk). Layar tampil bila salah satu entrinya
// ada di menu web akun yang login. Kunci: nama route, atau "route:kind" bila satu route melayani beberapa menu.
const PENGAJUAN = ["Leave Application", "Overtime Request", "WFH Schedule"];

export const WEB_MENU: Record<string, string[]> = {
  History: ["Attendance"],
  AttendanceCorrection: ["Attendance Request"],
  AttendanceCorrectionHistory: ["Attendance Request"],
  LeaveList: PENGAJUAN,
  "LeaveRequest:cuti": ["Leave Application"],
  "LeaveRequest:lembur": ["Overtime Request"],
  "LeaveRequest:wfh": ["WFH Schedule"],
  "LeaveRequest:dinas": ["Travel Request"],
  Overtime: ["Overtime Request"],
  Approval: [...PENGAJUAN, "Attendance Request"],
  PayslipList: ["Salary Slip"],
  TaxDetail: ["Salary Slip"],
  Appraisal: ["Appraisal"],
  AppraisalFeedback: ["Appraisal"],
  "HrService:shift_request": ["Shift Request"],
  "HrService:leave_encashment": ["Leave Encashment"],
  "HrService:grievance": ["Employee Grievance"],
  "HrService:training": ["Training Event", "Training Feedback"],
  "HrService:onboarding": ["Employee Onboarding"],
  StaffList: ["Employee"],
  StaffDetail: ["Employee"],
  StaffAttendance: ["Attendance"],
  StaffHistory: ["Attendance"],
  OfflineReview: ["Employee Checkin"],
  ProfileDocs: ["Employee Document"],
  ProfileUpload: ["Employee Document"],
  EmployeeDocumentDetail: ["Employee Document"],
  DocumentReview: ["Employee Document"],
  DocumentReviewDetail: ["Employee Document"],
  ProfileChangeReview: ["Profile Change Request"],
  ProfileChangeReviewDetail: ["Profile Change Request"],
  FaceReview: ["Face Enrollment"],
};

// Layar dasar aplikasi: tidak punya padanan menu di web, selalu tampil.
export const BASE_SCREENS = [
  "HomeMain",
  "Announcements",
  "Notifications",
  "Clock",
  "ProfileMain",
  "ProfileData",
  "ProfileEdit",
  "ProfilePhoto",
  "ProfileSecurity",
  "ProfilePassword",
  "FaceEnroll",
  "Tutorial",
];

// Nama tab di bar bawah -> layar akarnya.
const TAB_ROOT: Record<string, string> = {
  Beranda: "HomeMain",
  Absensi: "Clock",
  AbsensiTim: "StaffAttendance",
  Notifikasi: "Notifications",
  Cuti: "LeaveList",
  "Slip Gaji": "PayslipList",
  Profil: "ProfileMain",
};

export type CanOpen = (route: string, kind?: string) => boolean;

/** `links` = menu web akun ini; null = belum diketahui, jadi hanya layar dasar. Layar tak terdaftar ditolak. */
export const makeCanOpen =
  (links: string[] | null): CanOpen =>
  (route, kind) => {
    const name = TAB_ROOT[route] ?? route;
    if (BASE_SCREENS.includes(name)) return true;
    const needs =
      WEB_MENU[name] ??
      WEB_MENU[`${name}:${kind ?? (name === "LeaveRequest" ? "cuti" : "")}`];
    return !!links && !!needs && needs.some((n) => links.includes(n));
  };
