import { PersonalProfile } from "@/services/types";

export function isValidEmail(v: string) {
  return /^\S+@\S+\.\S+$/.test(v.trim());
}

export function isValidPhone(v: string) {
  return v.replace(/\D/g, "").length >= 8;
}

// Hanya isian yang punya sumber data: NIK, agama, dan NPWP selalu kosong di aplikasi, jadi tidak dihitung.
export function completeness(p: PersonalProfile) {
  const e = p.editable;
  const values = [
    p.fullName,
    p.birthDate,
    p.gender,
    e.maritalStatus,
    p.workEmail,
    p.idAddress,
    e.phone,
    e.personalEmail,
    e.address,
    e.family.length ? "ada" : "",
    [p.primaryEmergency, ...e.contacts].some((k) => k.name && k.name !== "—")
      ? "ada"
      : "",
  ];
  const filled = values.filter((v) => v && v !== "—").length;
  return {
    percent: Math.round((filled / values.length) * 100),
    missing: values.length - filled,
  };
}

export function initialsOf(nama: string) {
  return (
    nama
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0])
      .join("")
      .toUpperCase() || "?"
  );
}
