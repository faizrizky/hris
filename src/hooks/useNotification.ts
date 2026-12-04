import { useCallback, useEffect, useState } from "react";
import type { ScreenProps } from "@/navigation/types";
import { useFocusEffect } from "@react-navigation/native";
import { hrisApi } from "@/services/api";
import { describeError } from "@/services/api/http";
import { useSession } from "@/services/session";
import { AppNotification, type HrServiceKind } from "@/services/types";
import { setUnreadCount } from "@/navigation/notifBadge";
import { isInboxNotification } from "@/utils/notification";

export type NotificationTab = "inbox" | "announcements";

const HR_SERVICE_OF: Partial<Record<string, HrServiceKind>> = {
  "Shift Request": "shift_request",
  "Leave Encashment": "leave_encashment",
  "Employee Grievance": "grievance",
  "Training Event": "training",
};

export function useNotification({
  navigation,
}: Pick<ScreenProps, "navigation">) {
  const { employee } = useSession();
  const [items, setItems] = useState<AppNotification[] | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<NotificationTab>("inbox");
  const [announcementOpenId, setAnnouncementOpenId] = useState<string | null>(
    null,
  );
  const load = useCallback(() => {
    if (!employee) return;
    setErrorMessage(null);
    hrisApi
      .getNotificationInbox(employee.id)
      .then((all) => setItems(all.filter(isInboxNotification)))
      .catch((e) => setErrorMessage(describeError(e)));
  }, [employee]);
  useFocusEffect(load);
  const unreadCount = items === null ? 0 : items.filter((n) => !n.read).length;
  useEffect(() => {
    if (items !== null) setUnreadCount(unreadCount);
  }, [items, unreadCount]);
  const markRead = (ids?: string[]) => {
    if (!employee) return;
    hrisApi
      .markNotificationsRead(
        employee.id,
        ids ?? (items ?? []).filter((n) => !n.read).map((n) => n.id),
      )
      .then((all) => setItems(all.filter(isInboxNotification)))
      // Gagal menandai dibaca tidak kritis; daftar tetap seperti semula.
      .catch(() => {});
  };
  const open = async (n: AppNotification) => {
    if (!n.read) markRead([n.id]);
    const isSupervisor = employee?.role === "mss" || employee?.role === "hr";
    const isPending = n.tone === "warn" && isSupervisor;
    switch (n.documentType) {
      case "Employee Document":
        // HR meninjau di layar verifikasi; karyawan melihat daftar dokumennya.
        if (employee?.role === "hr" && n.tone === "warn") {
          // Buka tab sesuai konteks: permintaan ubah dokumen -> "Perubahan", lainnya -> "Menunggu".
          navigation.navigate("DocumentReview", {
            status:
              n.documentStatus === "Change Requested"
                ? "Change Requested"
                : "Pending",
          });
        } else {
          navigation.navigate("Profil", {
            screen: "ProfileDocs",
            initial: false,
          });
        }
        return;
      case "Employee Checkin":
        if (isPending) navigation.navigate("OfflineReview");
        return;
      case "Face Enrollment":
        // HR meninjau di web; karyawan membuka layar pendaftaran wajahnya.
        if (employee?.role !== "hr") {
          navigation.navigate("Profil", {
            screen: "FaceEnroll",
            initial: false,
          });
        }
        return;
      case "Registered Device":
        if (employee?.role !== "hr") {
          navigation.navigate("Profil", {
            screen: "ProfileSecurity",
            initial: false,
          });
        }
        return;
      case "Shift Request":
      case "Leave Encashment":
      case "Employee Grievance":
      case "Training Event": {
        // Kabar untuk penyetuju / HR ditindaklanjuti di web.
        if (isPending) return;
        const kind = HR_SERVICE_OF[n.documentType];
        if (kind) navigation.navigate("HrService", { kind });
        return;
      }
      case "HR Announcement":
        setAnnouncementOpenId(n.documentName ?? null);
        setActiveTab("announcements");
        return;
      case "Profile Change Request":
        if (employee?.role === "hr" && n.tone === "warn") {
          navigation.navigate("ProfileChangeReview");
        } else {
          navigation.navigate("Profil", {
            screen: "ProfileData",
            initial: false,
          });
        }
        return;
      case "Leave Application":
      case "Overtime Request":
      case "Travel Request":
      case "WFH Schedule":
      case "Attendance Request":
        if (isPending) {
          navigation.navigate("Approval");
          return;
        }
        if (n.documentType === "Attendance Request") {
          navigation.navigate("AttendanceCorrectionHistory");
        } else if (n.documentType === "Overtime Request") {
          navigation.navigate("Overtime");
        } else {
          navigation.navigate("LeaveList");
        }
        return;
    }
  };
  const groups: string[] = [];
  for (const n of items ?? [])
    if (!groups.includes(n.group)) groups.push(n.group);
  return {
    items,
    errorMessage,
    load,
    unreadCount,
    markRead,
    open,
    groups,
    activeTab,
    setActiveTab,
    announcementOpenId,
  };
}
