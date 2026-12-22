import { useMemo, useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { Text, TextInput } from "@/components/Text";
import { useConfirm } from "@/components/ConfirmDialog";
import { useT } from "@/i18n";
import { hrisApi } from "@/services/api";
import { describeError } from "@/services/api/http";
import { useSession } from "@/services/session";
import {
  EmergencyContact,
  FamilyMember,
  PersonalProfile,
} from "@/services/types";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { isValidPhone } from "@/utils/ProfileCompleteness";
import {
  ContactFields,
  MAX_CONTACTS,
  MAX_FAMILY,
  MemberFields,
  NEW_CONTACT,
  NEW_MEMBER,
} from "./PersonFields";

// Menambah anggota keluarga / kontak darurat langsung di halaman Data Profil.
// Mengubah atau menghapus data lama tetap lewat layar edit.
export function AddPeople({
  kind,
  profile,
  onSaved,
}: {
  kind: "family" | "contacts";
  profile: PersonalProfile;
  onSaved: () => void;
}) {
  const t = useT();
  const confirm = useConfirm();
  const { employee } = useSession();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const [rows, setRows] = useState<(FamilyMember | EmergencyContact)[]>([]);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const isFamily = kind === "family";
  const max = isFamily ? MAX_FAMILY : MAX_CONTACTS;
  const needsReason = !profile.canEditDirectly;

  const patchRow = (i: number, patch: object) =>
    setRows((prev) => prev.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  const save = async () => {
    if (!employee) return;
    if (rows.some((r) => !r.name.trim())) {
      setError(
        t(isFamily ? "pe.keluargaTidakLengkap" : "pe.kontakTidakLengkap"),
      );
      return;
    }
    if (
      !isFamily &&
      rows.some((r) => !isValidPhone((r as EmergencyContact).phone))
    ) {
      setError(t("pe.kontakTidakLengkap"));
      return;
    }
    if (needsReason && !reason.trim()) {
      setError(t("pc.alasanWajib"));
      return;
    }
    const data = {
      ...profile.editable,
      [kind]: [...profile.editable[kind], ...rows],
    };
    setIsSending(true);
    setError(null);
    try {
      if (needsReason) {
        await hrisApi.submitProfileChange(data, reason.trim());
        await confirm({
          title: t("pc.terkirimJudul"),
          message: t("pc.terkirimPesan"),
          tone: "info",
          confirmText: t("umum.mengerti"),
          cancelText: null,
        });
      } else {
        await hrisApi.savePersonalProfile(employee.id, data);
      }
      setRows([]);
      setReason("");
      onSaved();
    } catch (e) {
      setError(describeError(e));
    } finally {
      setIsSending(false);
    }
  };

  return (
    <>
      {rows.map((row, i) => (
        <View key={i} style={styles.box}>
          <Pressable
            style={styles.remove}
            hitSlop={8}
            onPress={() => setRows((prev) => prev.filter((_, j) => j !== i))}
          >
            <Text style={styles.removeText}>{t("pe.hapusKontak")}</Text>
          </Pressable>
          {isFamily ? (
            <MemberFields
              value={row as FamilyMember}
              onChange={(patch) => patchRow(i, patch)}
            />
          ) : (
            <ContactFields
              value={row as EmergencyContact}
              onChange={(patch) => patchRow(i, patch)}
            />
          )}
        </View>
      ))}

      {profile.editable[kind].length + rows.length < max ? (
        <Pressable
          style={styles.addBtn}
          onPress={() =>
            setRows((prev) => [...prev, isFamily ? NEW_MEMBER : NEW_CONTACT])
          }
        >
          <Text style={styles.addText}>
            {t(isFamily ? "pd.tambahKeluarga" : "pd.tambahKontak")}
          </Text>
        </Pressable>
      ) : null}

      {rows.length > 0 ? (
        <>
          {needsReason ? (
            <TextInput
              style={styles.input}
              value={reason}
              onChangeText={setReason}
              placeholder={t("pc.alasan")}
              placeholderTextColor={c.mutedLabel}
              multiline
            />
          ) : null}
          {error ? <Text style={styles.error}>{error}</Text> : null}
          <Pressable style={styles.save} disabled={isSending} onPress={save}>
            <Text style={styles.saveText}>
              {isSending
                ? t("pw.menyimpan")
                : t(needsReason ? "pc.kirim" : "pe.simpan")}
            </Text>
          </Pressable>
        </>
      ) : null}
    </>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    addBtn: {
      marginTop: 12,
      paddingVertical: 11,
      borderRadius: 12,
      backgroundColor: c.chip,
      alignItems: "center",
    },
    addText: { fontSize: 12, fontWeight: "700", color: c.accent },
    input: {
      borderWidth: 1,
      borderColor: c.fieldBorder,
      borderRadius: 12,
      paddingHorizontal: 13,
      paddingVertical: 12,
      fontSize: 13.5,
      fontWeight: "500",
      color: c.ink,
    },
    box: {
      marginTop: 14,
      paddingTop: 12,
      borderTopWidth: 1,
      borderTopColor: c.hair,
    },
    remove: { alignSelf: "flex-end" },
    removeText: { fontSize: 11.5, fontWeight: "700", color: c.bad.ink },
    error: { fontSize: 11.5, color: c.bad.ink, marginTop: 8 },
    save: {
      marginTop: 10,
      height: 46,
      borderRadius: 12,
      backgroundColor: c.accent,
      alignItems: "center",
      justifyContent: "center",
    },
    saveText: { fontSize: 13.5, fontWeight: "700", color: "#fff" },
  });
