import React, { useMemo } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import {
  Palette,
  secondaryButtonStyle,
  primaryButtonStyle,
} from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { useT } from "@/i18n";

export interface ApprovalStep {
  stepLabel: string;
  name: string;
  role: string;
}

export function ApprovalFlowCard({ steps }: { steps: ApprovalStep[] }) {
  const c = useTheme();
  const t = useT();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <View style={[styles.card, { marginTop: 12 }]}>
      <Text style={styles.cardTitle}>{t("ff.alur")}</Text>

      <View style={{ marginTop: 14 }}>
        {steps.map((s, i) => (
          <View key={s.stepLabel} style={styles.stepRow}>
            <View style={styles.rail}>
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{s.stepLabel}</Text>
              </View>
              {i < steps.length - 1 && <View style={styles.line} />}
            </View>

            <View style={styles.stepBody}>
              <Text style={styles.stepName}>{s.name}</Text>
              <Text style={styles.stepRole}>
                {t("ff.tahap", { n: i + 1, role: s.role })}
              </Text>
            </View>
          </View>
        ))}
      </View>
    </View>
  );
}

export function FormDoneView({
  title,
  waitingOn,
  rows,
  doc,
  onView,
  onHome,
}: {
  title: string;
  waitingOn: string;
  rows: { k: string; v: string }[];
  doc: string;
  onView: () => void;
  onHome: () => void;
}) {
  const c = useTheme();
  const t = useT();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <>
      <LinearGradient
        colors={[c.accent, c.accent2]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={styles.doneCard}
      >
        <View style={styles.doneCheck}>
          <Ionicons name="checkmark" size={30} color="#fff" />
        </View>
        <Text style={styles.doneTitle}>{title}</Text>
        <Text style={styles.doneSub}>
          {t("ff.menunggu", { nama: waitingOn })}
        </Text>
      </LinearGradient>

      <View style={[styles.card, { marginTop: 12 }]}>
        <View style={{ gap: 11 }}>
          {rows.map((r) => (
            <View key={r.k} style={styles.detailRow}>
              <Text style={styles.detailKey}>{r.k}</Text>
              <Text style={styles.detailValue}>{r.v}</Text>
            </View>
          ))}
        </View>

        <View style={styles.divider} />
        <Text style={styles.syncLabel}>{t("ff.tersinkron")}</Text>
        <Text style={styles.syncValue}>{doc}</Text>
      </View>

      <View style={styles.doneActions}>
        <Pressable style={styles.secondaryBtn} onPress={onView}>
          <Text style={styles.secondaryText}>{t("ff.lihat")}</Text>
        </Pressable>
        <Pressable style={styles.primaryBtn} onPress={onHome}>
          <Text style={styles.primaryText}>{t("ff.beranda")}</Text>
        </Pressable>
      </View>
    </>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    card: {
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 16,
      shadowColor: "#214F96",
      shadowOffset: { width: 0, height: 4 },
      shadowOpacity: 0.06,
      shadowRadius: 16,
      elevation: 3,
    },
    cardTitle: { fontSize: 13.5, fontWeight: "700", color: c.ink },

    stepRow: { flexDirection: "row", gap: 12 },
    rail: { alignItems: "center" },
    avatar: {
      width: 32,
      height: 32,
      borderRadius: 16,
      backgroundColor: c.info.bg,
      alignItems: "center",
      justifyContent: "center",
    },
    avatarText: { fontSize: 11, fontWeight: "700", color: c.info.ink },
    line: {
      width: 2,
      flex: 1,
      minHeight: 14,
      marginVertical: 4,
      backgroundColor: c.hair,
    },
    stepBody: { flex: 1, minWidth: 0, paddingTop: 5, paddingBottom: 14 },
    stepName: { fontSize: 12.5, fontWeight: "600", color: c.ink },
    stepRole: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 3,
    },

    doneCard: {
      borderRadius: 22,
      paddingHorizontal: 20,
      paddingVertical: 26,
      alignItems: "center",
    },
    doneCheck: {
      width: 62,
      height: 62,
      borderRadius: 31,
      backgroundColor: c.onDark.pill,
      alignItems: "center",
      justifyContent: "center",
    },
    doneTitle: {
      fontSize: 19,
      fontWeight: "800",
      color: "#fff",
      marginTop: 14,
    },
    doneSub: {
      fontSize: 12.5,
      fontWeight: "600",
      color: c.onDark.ink,
      marginTop: 5,
    },

    detailRow: {
      flexDirection: "row",
      justifyContent: "space-between",
      gap: 12,
    },
    detailKey: { fontSize: 12.5, fontWeight: "500", color: c.muted },
    detailValue: {
      flex: 1,
      fontSize: 12.5,
      fontWeight: "600",
      color: c.ink,
      textAlign: "right",
    },
    divider: { height: 1, backgroundColor: c.hair, marginVertical: 13 },
    syncLabel: { fontSize: 11, fontWeight: "600", color: c.muted },
    syncValue: {
      fontSize: 11,
      fontWeight: "600",
      color: c.info.ink,
      marginTop: 5,
    },

    doneActions: { flexDirection: "row", gap: 9, marginTop: 12 },
    secondaryBtn: {
      flex: 1,
      paddingVertical: 14,
      borderRadius: 12,
      ...secondaryButtonStyle(c),
      alignItems: "center",
    },
    secondaryText: { fontSize: 12.5, fontWeight: "700", color: c.btnSoftInk },
    primaryBtn: {
      ...primaryButtonStyle(c),
      flex: 1,
      paddingVertical: 14,
      borderRadius: 12,
      backgroundColor: c.accent,
      alignItems: "center",
    },
    primaryText: { fontSize: 12.5, fontWeight: "700", color: "#fff" },
  });
