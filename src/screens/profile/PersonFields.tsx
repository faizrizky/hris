import { useMemo, useState } from "react";
import { Keyboard, Pressable, StyleSheet, Switch, View } from "react-native";
import { Text, TextInput } from "@/components/Text";
import { DateSheet } from "@/components/DateSheet";
import { useT } from "@/i18n";
import { translateServerLabel } from "@/i18n/serverLabels";
import { EmergencyContact, FamilyMember } from "@/services/types";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { formatShortDateWithYear } from "@/utils/date";

// Nilai baku ERPNext; tampilannya mengikuti bahasa lewat terjemahkan().
const RELATIONSHIPS = [
  "Mother",
  "Father",
  "Sibling",
  "Spouse",
  "Friend",
  "Other",
];
const FAMILY_ROLES = [
  "Spouse",
  "Child",
  "Father",
  "Mother",
  "Sibling",
  "Other",
];
export const MAX_CONTACTS = 5;
export const MAX_FAMILY = 10;
export const NEW_CONTACT: EmergencyContact = {
  name: "",
  relation: "Other",
  phone: "",
};
export const NEW_MEMBER: FamilyMember = {
  name: "",
  relation: "Child",
  birthDate: null,
  dependent: false,
};

function RelationChips({
  options,
  value,
  onPick,
}: {
  options: string[];
  value: string;
  onPick: (v: string) => void;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <View style={styles.chipRow}>
      {options.map((h) => {
        const isOn = value === h;
        return (
          <Pressable
            key={h}
            onPress={() => onPick(h)}
            style={[styles.chip, isOn && styles.chipOn]}
          >
            <Text style={[styles.chipText, isOn && styles.chipTextOn]}>
              {translateServerLabel("relation", h)}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export function ContactFields({
  value,
  onChange,
}: {
  value: EmergencyContact;
  onChange: (patch: Partial<EmergencyContact>) => void;
}) {
  const t = useT();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <>
      <Text style={styles.label}>{t("pe.nama2")}</Text>
      <TextInput
        style={styles.input}
        value={value.name}
        onChangeText={(name) => onChange({ name })}
        placeholder={t("pe.namaPh")}
        placeholderTextColor={c.mutedLabel}
      />

      <Text style={styles.label}>{t("pe.hubungan")}</Text>
      <RelationChips
        options={RELATIONSHIPS}
        value={value.relation}
        onPick={(relation) => onChange({ relation })}
      />

      <Text style={styles.label}>{t("pe.telepon")}</Text>
      <TextInput
        style={styles.input}
        value={value.phone}
        onChangeText={(phone) => onChange({ phone })}
        placeholder="08xx xxxx xxxx"
        placeholderTextColor={c.mutedLabel}
        keyboardType="phone-pad"
      />
    </>
  );
}

export function MemberFields({
  value,
  onChange,
}: {
  value: FamilyMember;
  onChange: (patch: Partial<FamilyMember>) => void;
}) {
  const t = useT();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const [isPickingDate, setIsPickingDate] = useState(false);
  return (
    <>
      <Text style={styles.label}>{t("pe.nama2")}</Text>
      <TextInput
        style={styles.input}
        value={value.name}
        onChangeText={(name) => onChange({ name })}
        placeholder={t("pe.namaPh")}
        placeholderTextColor={c.mutedLabel}
      />

      <Text style={styles.label}>{t("pe.hubungan")}</Text>
      <RelationChips
        options={FAMILY_ROLES}
        value={value.relation}
        onPick={(relation) => onChange({ relation })}
      />

      <Text style={styles.label}>{t("pe.tglLahir")}</Text>
      <Pressable
        style={styles.input}
        onPress={() => {
          Keyboard.dismiss();
          setIsPickingDate(true);
        }}
      >
        <Text
          style={{
            fontSize: 13,
            color: value.birthDate ? c.ink : c.mutedLabel,
          }}
        >
          {value.birthDate
            ? formatShortDateWithYear(value.birthDate)
            : t("pe.pilihTgl")}
        </Text>
      </Pressable>

      <View style={styles.switchRow}>
        <Text style={styles.switchText}>{t("pe.tanggungan")}</Text>
        <Switch
          value={value.dependent}
          onValueChange={(dependent) => onChange({ dependent })}
          trackColor={{ false: c.track, true: c.accent }}
          thumbColor="#fff"
        />
      </View>

      <DateSheet
        visible={isPickingDate}
        title={t("pe.tglLahir")}
        hint={t("pe.tglLahirHint")}
        value={value.birthDate}
        allow="past"
        onPick={(birthDate) => onChange({ birthDate })}
        onClear={() => onChange({ birthDate: null })}
        onClose={() => setIsPickingDate(false)}
      />
    </>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    label: {
      fontSize: 10,
      fontWeight: "600",
      letterSpacing: 0.6,
      textTransform: "uppercase",
      color: c.mutedLabel,
      marginTop: 14,
      marginBottom: 8,
    },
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
    chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 7 },
    chip: {
      paddingHorizontal: 14,
      paddingVertical: 9,
      borderRadius: 999,
      borderWidth: 1,
      borderColor: c.panelBorder,
    },
    chipOn: { backgroundColor: c.accent, borderColor: c.accent },
    chipText: { fontSize: 12, fontWeight: "600", color: c.muted },
    chipTextOn: { color: "#fff" },
    switchRow: {
      flexDirection: "row",
      alignItems: "center",
      justifyContent: "space-between",
      marginTop: 14,
    },
    switchText: { fontSize: 12.5, fontWeight: "700", color: c.ink },
  });
