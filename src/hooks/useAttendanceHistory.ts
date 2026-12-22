import { useState } from "react";
import { hrisApi } from "@/services/api";
import { useSession } from "@/services/session";
import { AttendanceStatus } from "@/services/types";
import { useLoad } from "@/hooks/useLoad";
import { getMonthName } from "@/utils/date";
import { useT, getActiveLanguage } from "@/i18n";

export type Filter = "semua" | "telat" | "izin";

const monthKey = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;

// 12 bulan terakhir, bulan ini paling atas.
const MONTHS = Array.from({ length: 12 }, (_, i) => {
  const now = new Date();
  return monthKey(new Date(now.getFullYear(), now.getMonth() - i, 1));
});

export function monthLabel(key: string) {
  const [y, m] = key.split("-").map(Number);
  return `${getMonthName(new Date(y!, m! - 1, 1))} ${y}`;
}

export function useAttendanceHistory() {
  const t = useT();
  const { employee } = useSession();
  const [month, setMonth] = useState(() => monthKey(new Date()));
  const history = useLoad(
    () =>
      employee
        ? hrisApi.getAttendanceHistory(employee.id, month)
        : Promise.resolve([]),
    `${employee?.id}|${month}`,
  );
  // Disaring juga di sini: server lama mengabaikan `month` dan data bulan
  // sebelumnya masih tampil selama bulan baru dimuat.
  const records = history.data?.filter((r) => r.date.startsWith(month)) ?? null;
  const [filter, setFilter] = useState<Filter>("semua");
  const isHistoryLoading = history.isLoading;
  const all = records ?? [];
  const count = (s: AttendanceStatus) =>
    all.filter((r) => r.status === s).length;
  const presentCount = count("hadir");
  const lateMinutes = count("telat");
  const permission = count("izin");
  const percent = all.length
    ? `${(((presentCount + lateMinutes) / all.length) * 100).toFixed(1).replace(".", getActiveLanguage() === "en" ? "." : ",")}%`
    : "–";
  const filtered = all.filter((r) => filter === "semua" || r.status === filter);
  const chips: { key: Filter; label: string }[] = [
    { key: "semua", label: monthLabel(month) },
    { key: "telat", label: t("ab.telatN", { n: lateMinutes }) },
    { key: "izin", label: t("ab.izinN", { n: permission }) },
  ];
  return {
    history,
    records,
    month,
    setMonth,
    months: MONTHS,
    filter,
    setFilter,
    isHistoryLoading,
    presentCount,
    lateMinutes,
    permission,
    percent,
    filtered,
    chips,
  };
}
