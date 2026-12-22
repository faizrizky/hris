import { useMemo } from "react";
import { StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { LinearGradient } from "expo-linear-gradient";
import { StatusBadge } from "@/components/StatusBadge";
import { Skeleton } from "@/components/Skeleton";
import { leaveDecisionBadge } from "@/constants/statusLabels";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { useT } from "@/i18n";
import type { LeaveBalance, LeaveRequest } from "@/services/types";
import { AttachmentList } from "./AttachmentList";

export function LeaveBalanceCard({
  balances,
  isLoading,
}: {
  balances: LeaveBalance[] | null;
  isLoading: boolean;
}) {
  const c = useTheme();
  const t = useT();
  const styles = useMemo(() => makeStyles(c), [c]);
  const leaveBalance = (balances ?? []).find((b) => b.type === "cuti");
  const sickBalance = (balances ?? []).find((b) => b.type === "sakit");
  const usedAmount = leaveBalance
    ? leaveBalance.total - leaveBalance.remaining
    : 0;
  const remainingPercent =
    leaveBalance && leaveBalance.total
      ? (leaveBalance.remaining / leaveBalance.total) * 100
      : 0;

  return (
    <View style={styles.heroShadow}>
      <LinearGradient
        colors={[c.accent, c.accent2]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={styles.heroCard}
      >
        <View style={styles.heroBlob} />

        <Text style={styles.heroLabel}>
          {t("cl.saldoTahunan", { y: new Date().getFullYear() })}
        </Text>

        {isLoading ? (
          <Skeleton
            width={132}
            height={30}
            radius={8}
            color={c.onDark.pill}
            style={{ marginTop: 10 }}
          />
        ) : (
          <View style={styles.balanceRow}>
            <Text style={styles.balanceBig}>
              {leaveBalance?.remaining ?? "–"}
            </Text>
            <Text style={styles.balanceTotal}>
              / {leaveBalance?.total ?? "–"}{" "}
              {t(`unit.${leaveBalance?.unit ?? "hari"}`)}
            </Text>
          </View>
        )}

        <View style={styles.bar}>
          <View style={[styles.barFill, { width: `${remainingPercent}%` }]} />
        </View>

        <View style={styles.heroBoxes}>
          <View style={styles.heroBox}>
            <Text style={styles.heroBoxLabel}>{t("cl.terpakai")}</Text>
            {isLoading ? (
              <Skeleton
                width={62}
                height={14}
                radius={5}
                color={c.onDark.pill}
                style={{ marginTop: 6 }}
              />
            ) : (
              <Text style={styles.heroBoxValue}>
                {usedAmount} {t(`unit.${leaveBalance?.unit ?? "hari"}`)}
              </Text>
            )}
          </View>
          <View style={styles.heroBox}>
            <Text style={styles.heroBoxLabel}>{t("cl.sisaSakit")}</Text>
            {isLoading ? (
              <Skeleton
                width={62}
                height={14}
                radius={5}
                color={c.onDark.pill}
                style={{ marginTop: 6 }}
              />
            ) : (
              <Text style={styles.heroBoxValue}>
                {sickBalance
                  ? `${sickBalance.remaining} ${t(`unit.${sickBalance.unit}`)}`
                  : "–"}
              </Text>
            )}
          </View>
        </View>
      </LinearGradient>
    </View>
  );
}

export function LeaveRequestCard({ item }: { item: LeaveRequest }) {
  const c = useTheme();
  const t = useT();
  const styles = useMemo(() => makeStyles(c), [c]);
  const badge = leaveDecisionBadge(item.decision);
  return (
    <View style={styles.reqCard}>
      <View style={styles.reqTop}>
        <View style={{ flex: 1, minWidth: 0 }}>
          <Text style={styles.reqType}>{item.label}</Text>
          <Text style={styles.reqMeta}>{item.reason}</Text>
        </View>
        <StatusBadge label={badge.label} tone={badge.tone} variant="compact" />
      </View>

      <AttachmentList items={item.attachments} />

      <View style={styles.divider} />

      <View style={styles.approverRow}>
        <View style={styles.approverAvatar}>
          <Text style={styles.approverInitials}>{item.approverInitials}</Text>
        </View>
        <Text style={styles.approverName}>
          {t("cl.approver", { nama: item.approverName })}
        </Text>
        <Text style={styles.stage}>{item.stage}</Text>
      </View>
    </View>
  );
}

export function RequestCardSkeleton() {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <>
      {[0, 1].map((i) => (
        <View key={i} style={styles.reqCard}>
          <View style={styles.reqTop}>
            <View style={{ flex: 1, minWidth: 0, gap: 7 }}>
              <Skeleton width="64%" height={12} radius={4} />
              <Skeleton width="88%" height={10} radius={4} />
            </View>
            <Skeleton width={62} height={20} radius={8} />
          </View>

          <View style={styles.divider} />

          <View style={styles.approverRow}>
            <Skeleton width={26} height={26} radius={9} />
            <Skeleton width="46%" height={10} radius={4} />
          </View>
        </View>
      ))}
    </>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    heroShadow: {
      borderRadius: 22,
      shadowColor: c.accent2,
      shadowOffset: { width: 0, height: 10 },
      shadowOpacity: 0.26,
      shadowRadius: 26,
      elevation: 6,
    },
    heroCard: { borderRadius: 22, padding: 18, overflow: "hidden" },
    heroBlob: {
      position: "absolute",
      right: -40,
      top: -40,
      width: 140,
      height: 140,
      borderRadius: 70,
      backgroundColor: c.onDark.surface,
    },
    heroLabel: {
      fontSize: 12,
      fontWeight: "600",
      color: c.onDark.ink,
    },
    balanceRow: {
      flexDirection: "row",
      alignItems: "flex-end",
      gap: 8,
      marginTop: 8,
    },
    balanceBig: {
      fontSize: 44,
      lineHeight: 46,
      fontWeight: "800",
      letterSpacing: -1.8,
      color: "#fff",
    },
    balanceTotal: {
      fontSize: 14,
      fontWeight: "600",
      color: c.onDark.ink,
      paddingBottom: 5,
    },
    bar: {
      height: 7,
      borderRadius: 4,
      backgroundColor: c.onDark.pill,
      marginTop: 14,
      overflow: "hidden",
    },
    barFill: { height: "100%", borderRadius: 4, backgroundColor: "#fff" },
    heroBoxes: { flexDirection: "row", gap: 10, marginTop: 14 },
    heroBox: {
      flex: 1,
      backgroundColor: c.onDark.track,
      borderRadius: 13,
      paddingHorizontal: 12,
      paddingVertical: 10,
    },
    heroBoxLabel: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.onDark.ink,
    },
    heroBoxValue: {
      fontSize: 15,
      fontWeight: "700",
      color: "#fff",
      marginTop: 3,
    },
    reqCard: {
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 15,
      marginBottom: 10,
      shadowColor: "#214F96",
      shadowOffset: { width: 0, height: 4 },
      shadowOpacity: 0.06,
      shadowRadius: 16,
      elevation: 3,
    },
    reqTop: {
      flexDirection: "row",
      justifyContent: "space-between",
      alignItems: "flex-start",
      gap: 10,
    },
    reqType: { fontSize: 13.5, fontWeight: "700", color: c.ink },
    reqMeta: {
      fontSize: 11.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 4,
    },
    divider: { height: 1, backgroundColor: c.hair, marginVertical: 12 },
    approverRow: { flexDirection: "row", alignItems: "center", gap: 8 },
    approverAvatar: {
      width: 22,
      height: 22,
      borderRadius: 11,
      backgroundColor: c.info.bg,
      alignItems: "center",
      justifyContent: "center",
    },
    approverInitials: { fontSize: 9, fontWeight: "700", color: c.info.ink },
    approverName: {
      fontSize: 11,
      fontWeight: "500",
      color: c.muted,
      flex: 1,
    },
    stage: { fontSize: 10.5, fontWeight: "600", color: c.accent },
  });
