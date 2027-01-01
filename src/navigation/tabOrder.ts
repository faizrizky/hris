import type { Role } from "@/services/types";
import type { CanOpen } from "@/navigation/webMenu";

// Urutan tab di bar bawah; tab kedua bergantung peran. Tab yang tidak ada di menu web akun ini tidak tampil.
export const tabOrder = (
  role: Role | undefined,
  canOpen: CanOpen,
): string[] => {
  const second =
    role === "mss" ? "Approval" : role === "hr" ? "AbsensiTim" : "Absensi";
  return [
    "Beranda",
    canOpen(second) ? second : "Absensi",
    "Notifikasi",
    "Slip Gaji",
    "Profil",
  ].filter((tab) => canOpen(tab));
};
