// Implementasi HrisApi pakai data dummy (Fase 1 — mocking).
// Fase 2 tinggal buat src/services/api/erpnextApi.ts yang implement interface
// yang sama, lalu ganti export di src/services/api/index.ts. Komponen layar
// tidak perlu diubah sama sekali.

import { WEB_MENU } from "@/navigation/webMenu";
import {
  AttendanceCorrectionRequest,
  AttendanceRecord,
  ClockState,
  Employee,
  HrisApi,
  LeaveBalance,
  LeaveRequest,
  Payslip,
  OvertimeRecord,
  AppNotification,
  TaxSummary,
  Appraisal,
  Staff,
  StaffDirectory,
  FeedItem,
  PersonalProfile,
  EditableProfile,
  EmployeeDocument,
  DocCategory,
  SecurityInfo,
  SecurityToggleKey,
  EmploymentSlice,
  Colleague,
  LeaveApprover,
  Role,
} from "../types";
import {
  MOCK_ATTENDANCE,
  MOCK_EMPLOYEES,
  MOCK_LEAVE_BALANCES,
  MOCK_LEAVE_REQUESTS,
  MOCK_FEED,
  MOCK_PAYSLIPS,
  MOCK_PENDING_APPROVALS,
  MOCK_CORRECTIONS,
  MOCK_OVERTIMES,
  MOCK_INBOX,
  MOCK_TAX,
  MOCK_APPRAISAL,
  MOCK_STAFF,
  TOTAL_ACTIVE_EMPLOYEES,
  MOCK_PROFILE,
  MOCK_DOCUMENTS,
  MOCK_SECURITY,
  MOCK_EMPLOYMENT,
} from "./mockData";

const delay = (ms = 300) => new Promise((resolve) => setTimeout(resolve, ms));

// State in-memory sederhana supaya interaksi (clock in/out, ajukan cuti,
// approve/reject) terlihat "nyata" selama fase mocking, tanpa persist ke disk.
let clockState: ClockState = {
  clockedIn: false,
  lastCheckIn: null,
  lastCheckOut: null,
};
let leaveRequests: LeaveRequest[] = [...MOCK_LEAVE_REQUESTS];
let attendanceCorrections: AttendanceCorrectionRequest[] = [
  ...MOCK_CORRECTIONS,
];
let inbox: AppNotification[] = [...MOCK_INBOX];
let pendingApprovals: LeaveRequest[] = [...MOCK_PENDING_APPROVALS];
let currentEmployee: Employee = MOCK_EMPLOYEES.ess;
let personalProfile: PersonalProfile = MOCK_PROFILE;
let documents: EmployeeDocument[] = [...MOCK_DOCUMENTS];
let security: SecurityInfo = MOCK_SECURITY;

export const mockApi: HrisApi = {
  async login(email: string, _password: string): Promise<Employee> {
    await delay();
    // Mocking: email apa saja bisa login, role ditentukan dari prefix email
    // (ess@, mss@, hr@) supaya gampang dites tiga role tanpa backend.
    const prefix = email.split("@")[0]?.toLowerCase();
    currentEmployee = MOCK_EMPLOYEES[prefix] ?? MOCK_EMPLOYEES.ess;
    return currentEmployee;
  },

  async registerDevice() {
    return { status: "Approved" as const, isTutorialSeen: false };
  },

  async getCurrentEmployee(): Promise<Employee> {
    await delay(100);
    return currentEmployee;
  },

  async logout(): Promise<void> {
    await delay(50);
  },

  async getClockState(_employeeId: string): Promise<ClockState> {
    await delay(150);
    return clockState;
  },

  async getWorkLocations() {
    return {
      locations: [],
      mode: "Off" as const,
      maxAccuracyM: 100,
      wfhToday: false,
      requireLocation: false,
    };
  },

  async getFaceStatus() {
    return {
      state: "none" as const,
      graceUntil: null,
      note: null,
      profileUrl: null,
      minProfile: 36,
      minCheckin: 36,
      requireEnrollment: false,
    };
  },

  async logFaceCheck() {
    await delay(10);
  },

  async getFaceEnrollmentsForReview() {
    await delay();
    return [];
  },

  async decideFaceEnrollment() {
    await delay();
  },

  async submitFaceEnrollment() {
    await delay();
    return { scoreProfile: 85 };
  },

  async submitProfilePhoto() {
    await delay();
    return { scoreFace: null, belowMin: false };
  },

  async clockIn(_employeeId: string): Promise<ClockState> {
    await delay();
    const now = new Date();
    clockState = {
      clockedIn: true,
      lastCheckIn: now.toTimeString().slice(0, 5),
      lastCheckOut: null,
    };
    return clockState;
  },

  async clockOut(_employeeId: string): Promise<ClockState> {
    await delay();
    const now = new Date();
    clockState = {
      ...clockState,
      clockedIn: false,
      lastCheckOut: now.toTimeString().slice(0, 5),
    };
    return clockState;
  },

  async getAttendanceHistory(_employeeId: string): Promise<AttendanceRecord[]> {
    await delay();
    return MOCK_ATTENDANCE;
  },

  async getAttendanceCorrections(
    employeeId: string,
  ): Promise<AttendanceCorrectionRequest[]> {
    await delay();
    return attendanceCorrections.filter((r) => r.employeeId === employeeId);
  },

  async getOvertimes(employeeId: string): Promise<OvertimeRecord[]> {
    await delay();
    return MOCK_OVERTIMES.filter((r) => r.employeeId === employeeId);
  },

  async getStaffAttendanceHistory(staffId: string) {
    return this.getAttendanceHistory(staffId);
  },

  async getDocumentsForReview() {
    return [];
  },

  async decideDocument() {},

  async requestDocumentChange() {},

  async replaceDocumentFile() {},

  async getTeamAppraisals() {
    return [];
  },

  async getHrService() {
    return { items: [], fields: [], notice: null };
  },

  async submitHrService() {},

  async getFeedbackForm(employeeId: string) {
    return {
      employeeId,
      employeeName: "—",
      cycle: "—",
      criteria: [],
      goals: [],
      mine: null,
    };
  },

  async submitFeedback() {},

  async registerPushToken() {},

  async unregisterPushToken() {},

  async getLanguage() {
    return null;
  },

  async setLanguage(_language: "id" | "en") {},

  async getLeaveBalances(_employeeId: string): Promise<LeaveBalance[]> {
    await delay(150);
    return MOCK_LEAVE_BALANCES;
  },

  async getLeaveRequests(employeeId: string): Promise<LeaveRequest[]> {
    await delay();
    return leaveRequests.filter((r) => r.employeeId === employeeId);
  },

  async submitLeaveRequest(input): Promise<LeaveRequest> {
    await delay();
    const requester = MOCK_EMPLOYEES[input.employeeId];
    const created: LeaveRequest = {
      id: `l${Date.now()}`,
      employeeId: input.employeeId,
      employeeName: requester?.fullName ?? "—",
      employeeInitials: requester?.avatarInitials ?? "—",
      employeeJobTitle: requester?.jobTitle ?? "—",
      type: input.type,
      label: input.label,
      reason: input.reason,
      delegateName: input.delegateName ?? null,
      stage: "Tahap 1 dari 2",
      quota: "—",
      approverName: "Bayu P. → HR",
      approverInitials: "BP",
      decision: null,
      createdAt: new Date().toISOString().slice(0, 10),
    };
    leaveRequests = [created, ...leaveRequests];
    return created;
  },

  async submitAttendanceCorrection(
    input,
  ): Promise<AttendanceCorrectionRequest> {
    await delay();
    const created: AttendanceCorrectionRequest = {
      id: `c${Date.now()}`,
      employeeId: input.employeeId,
      date: input.date,
      requestedCheckIn: input.requestedCheckIn,
      requestedCheckOut: input.requestedCheckOut,
      reason: input.reason,
      status: "pending",
    };
    attendanceCorrections = [created, ...attendanceCorrections];
    return created;
  },

  async getPendingApprovals(_approverId: string): Promise<LeaveRequest[]> {
    await delay();
    return pendingApprovals.filter((r) => r.decision === null);
  },

  async decideLeaveRequest(
    requestId: string,
    decision: "approve" | "reject",
  ): Promise<LeaveRequest> {
    await delay();
    pendingApprovals = pendingApprovals.map((r) =>
      r.id === requestId ? { ...r, decision } : r,
    );
    const updated = pendingApprovals.find((r) => r.id === requestId);
    if (!updated) throw new Error("Leave request not found");
    return updated;
  },

  async getPayslips(_employeeId: string): Promise<Payslip[]> {
    await delay();
    return MOCK_PAYSLIPS;
  },

  async getTaxSummary(_employeeId: string): Promise<TaxSummary> {
    await delay();
    return MOCK_TAX;
  },

  async getAppraisal(_employeeId: string): Promise<Appraisal | null> {
    await delay();
    return MOCK_APPRAISAL;
  },

  async getStaffDirectory(employeeId: string): Promise<StaffDirectory> {
    await delay();
    const caller = Object.values(MOCK_EMPLOYEES).find(
      (e) => e.id === employeeId,
    );

    // HR melihat semua; atasan hanya bawahan langsungnya. Penyaringan hak
    // akses ada di service, bukan di layar — di Fase 2 ini jadi tugas backend.
    const items: Staff[] =
      caller?.role === "hr"
        ? MOCK_STAFF
        : MOCK_STAFF.filter((s) => s.manager === caller?.fullName);

    return { totalActive: TOTAL_ACTIVE_EMPLOYEES, items };
  },

  async getWebMenu(): Promise<string[]> {
    return Object.values(WEB_MENU).flat();
  },

  async getEmploymentSummary(
    employeeId: string,
  ): Promise<EmploymentSlice[] | null> {
    await delay();
    const caller = Object.values(MOCK_EMPLOYEES).find(
      (e) => e.id === employeeId,
    );
    if (caller?.role !== "hr") return null;
    return MOCK_EMPLOYMENT;
  },

  async getColleagues(employeeId: string): Promise<Colleague[]> {
    await delay();
    const caller = MOCK_EMPLOYEES[employeeId];
    if (!caller) return [];

    return MOCK_STAFF.filter(
      (s) => s.department === caller.department && s.id !== employeeId,
    ).map((s) => ({
      id: s.id,
      initials: s.initials,
      fullName: s.fullName,
      jobTitle: s.jobTitle,
    }));
  },

  async getFeed(_employeeId: string, _role: Role): Promise<FeedItem[]> {
    await delay(150);
    return MOCK_FEED;
  },

  async getNotificationInbox(_employeeId: string): Promise<AppNotification[]> {
    await delay();
    return inbox;
  },

  async markNotificationsRead(
    _employeeId: string,
    ids?: string[],
  ): Promise<AppNotification[]> {
    await delay(120);
    // Status baca disimpan di service, bukan di layar — supaya tidak hilang
    // saat layarnya ditinggal lalu dibuka lagi.
    inbox = inbox.map((n) =>
      !ids || ids.includes(n.id) ? { ...n, read: true } : n,
    );
    return inbox;
  },

  async getPersonalProfile(_employeeId: string): Promise<PersonalProfile> {
    await delay();
    return personalProfile;
  },

  async syncOfflineCheckins() {
    return { sent: 0, remaining: 0 };
  },

  async getOfflineCheckins() {
    return [];
  },

  async decideOfflineCheckin() {},

  async getAnnouncements() {
    return [];
  },

  async submitProfileChange() {},

  async getMyProfileChanges() {
    return [];
  },

  async getProfileChangesForReview() {
    return [];
  },

  async decideProfileChange() {},

  async savePersonalProfile(
    _employeeId: string,
    data: EditableProfile,
  ): Promise<PersonalProfile> {
    await delay(200);
    personalProfile = { ...personalProfile, editable: data };
    return personalProfile;
  },

  async getDocuments(_employeeId: string): Promise<EmployeeDocument[]> {
    await delay();
    return documents;
  },

  async uploadDocument(
    _employeeId: string,
    input: {
      category: DocCategory;
      ext: string;
      name: string;
      sizeLabel: string;
      expiresOn?: string;
      file?: { uri: string; name: string; mimeType: string };
    },
  ): Promise<EmployeeDocument[]> {
    await delay(400);
    const baru: EmployeeDocument = {
      id: `d${Date.now()}`,
      category: input.category,
      ext: input.ext,
      name: input.name,
      sizeLabel: input.sizeLabel,
      dateLabel: input.expiresOn
        ? `berlaku s.d. ${input.expiresOn}`
        : "baru diunggah",
      status: "pending",
    };
    documents = [baru, ...documents];
    return documents;
  },

  async getSecurityInfo(_employeeId: string): Promise<SecurityInfo> {
    await delay();
    return security;
  },

  async setSecurityToggle(
    _employeeId: string,
    key: SecurityToggleKey,
    isEnabled: boolean,
  ): Promise<SecurityInfo> {
    await delay(120);
    security = {
      ...security,
      toggles: security.toggles.map((t) =>
        t.key === key ? { ...t, isEnabled } : t,
      ),
    };
    return security;
  },

  async logoutDevice(
    _employeeId: string,
    sessionIds: string[],
  ): Promise<SecurityInfo> {
    await delay(300);
    security = {
      ...security,
      devices: security.devices.filter(
        (d) => d.current || !d.sessionIds.some((i) => sessionIds.includes(i)),
      ),
    };
    return security;
  },

  async changePassword(
    _employeeId: string,
    _current: string,
    _next: string,
  ): Promise<void> {
    await delay(400);
    security = { ...security, passwordChangedDaysAgo: 0 };
  },

  async getLeaveApprover(): Promise<LeaveApprover | null> {
    return { id: "mock", fullName: "Bayu Pratama", initials: "BP" };
  },
};
