import { Arcs } from "@/components/Arcs";
import { usePullRefresh } from "@/hooks/usePullRefresh";
import { useMemo } from "react";
import { usePagedList } from "@/hooks/usePagedList";
import { searchableText } from "@/utils/searchText";
import { ListSearchBar } from "@/components/ListSearchBar";
import { PagedItems } from "@/components/PagedItems";
import { type ScreenProps } from "@/navigation/types";
import { Pressable, StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { RevealScrollView as ScrollView } from "@/components/Reveal";
import { Ionicons } from "@expo/vector-icons";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { ErrorState } from "@/components/ErrorState";
import { Skeleton } from "@/components/Skeleton";
import {
  ATTENDANCE_STATUS_LABEL,
  ATTENDANCE_STATUS_TONE,
} from "@/constants/statusLabels";
import { getShortMonth, getWeekdayName, formatNumericDate } from "@/utils/date";
import { useT } from "@/i18n";
import { goBackAnimated } from "@/navigation/navigationBack";
import { useStaffHistory } from "@/hooks/useStaffHistory";

export function StaffHistoryScreen({ navigation, route }: ScreenProps) {
  const {
    reload,
    staff,
    errorMessage,
    setErrorMessage,
    setAttempt,
    isLoading,
    items,
    countBy,
  } = useStaffHistory({ route });
  const t = useT();
  const insets = useSafeAreaInsets();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(reload);
  const paged = usePagedList(items, searchableText);
  return (
    <View style={styles.container}>
      <Arcs />
      <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
        <Pressable
          style={styles.backBtn}
          onPress={() => goBackAnimated(navigation)}
        >
          <Ionicons name="chevron-back" size={18} color={c.ink} />
        </Pressable>
        <View style={{ flex: 1, minWidth: 0 }}>
          {isLoading ? (
            <Skeleton width={140} height={15} radius={5} />
          ) : (
            <Text style={styles.headerTitle} numberOfLines={1}>
              {staff?.fullName ?? t("stf.karyawan")}
            </Text>
          )}
          <Text style={styles.headerSub}>{t("stf.riwayatAbsensi")}</Text>
        </View>
      </View>

      {items.length > 0 ? (
        <ListSearchBar
          inset
          value={paged.query}
          onChangeText={paged.changeQuery}
        />
      ) : null}
      <ScrollView
        refreshControl={refreshControl}
        contentContainerStyle={styles.content}
      >
        {errorMessage ? (
          <ErrorState
            message={errorMessage}
            onRetry={() => {
              setErrorMessage(null);
              setAttempt((n) => n + 1);
            }}
          />
        ) : null}
        <View style={styles.recapCard}>
          <Recap
            value={isLoading ? "–" : countBy("hadir")}
            label={t("st.hadir")}
            tone={c.ok.ink}
          />
          <View style={styles.recapDivider} />
          <Recap
            value={isLoading ? "–" : countBy("telat")}
            label={t("st.telat")}
            tone={c.warn.ink}
          />
          <View style={styles.recapDivider} />
          <Recap
            value={isLoading ? "–" : countBy("izin")}
            label={t("st.izin")}
            tone={c.info.ink}
          />
        </View>

        <View style={{ gap: 10, marginTop: 12 }}>
          {isLoading ? (
            [0, 1, 2, 3, 4].map((i) => (
              <View key={i} style={styles.row}>
                <Skeleton width={40} height={40} radius={13} />
                <View style={{ flex: 1, gap: 7 }}>
                  <Skeleton width="45%" height={12} radius={4} />
                  <Skeleton width="70%" height={10} radius={4} />
                </View>
                <Skeleton width={48} height={20} radius={8} />
              </View>
            ))
          ) : (
            <PagedItems
              paged={paged}
              renderItem={(r) => {
                const tone = c[ATTENDANCE_STATUS_TONE[r.status]];
                return (
                  <View key={r.id} style={styles.row}>
                    <View style={styles.dateChip}>
                      <Text style={styles.dateDay}>
                        {formatNumericDate(r.date)}
                      </Text>
                      <Text style={styles.dateMonth}>
                        {getShortMonth(r.date)}
                      </Text>
                    </View>

                    <View style={{ flex: 1, minWidth: 0 }}>
                      <Text style={styles.dow}>{getWeekdayName(r.date)}</Text>
                      <Text style={styles.detail}>
                        {r.checkIn ?? "—"} — {r.checkOut ?? "—"} ·{" "}
                        {r.durationLabel ?? "—"}
                      </Text>
                    </View>

                    <View style={[styles.badge, { backgroundColor: tone.bg }]}>
                      <Text style={[styles.badgeText, { color: tone.ink }]}>
                        {ATTENDANCE_STATUS_LABEL[r.status]}
                      </Text>
                    </View>
                  </View>
                );
              }}
            />
          )}
        </View>
      </ScrollView>
    </View>
  );
}

function Recap({
  value,
  label,
  tone,
}: {
  value: number | string;
  label: string;
  tone: string;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <View style={{ flex: 1, alignItems: "center" }}>
      <Text style={[styles.recapValue, { color: tone }]}>{value}</Text>
      <Text style={styles.recapLabel}>{label}</Text>
    </View>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    container: { flex: 1, backgroundColor: c.bg },
    header: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      paddingHorizontal: 20,
      paddingBottom: 14,
    },
    backBtn: {
      width: 36,
      height: 36,
      borderRadius: 12,
      backgroundColor: c.card,
      alignItems: "center",
      justifyContent: "center",
    },
    headerTitle: { fontSize: 15, fontWeight: "700", color: c.ink },
    headerSub: {
      fontSize: 11,
      fontWeight: "500",
      color: c.muted,
      marginTop: 2,
    },

    content: { paddingHorizontal: 18, paddingTop: 4, paddingBottom: 170 },

    recapCard: {
      flexDirection: "row",
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      borderRadius: 20,
      paddingVertical: 16,
    },
    recapDivider: { width: 1, backgroundColor: c.hair },
    recapValue: { fontSize: 20, lineHeight: 21, fontWeight: "800" },
    recapLabel: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 5,
    },

    row: {
      flexDirection: "row",
      alignItems: "center",
      gap: 11,
      borderRadius: 18,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      paddingHorizontal: 15,
      paddingVertical: 14,
    },
    dateChip: {
      width: 40,
      height: 40,
      borderRadius: 13,
      backgroundColor: c.chip,
      alignItems: "center",
      justifyContent: "center",
    },
    dateDay: {
      fontSize: 14,
      lineHeight: 15,
      fontWeight: "800",
      color: c.ink,
    },
    dateMonth: {
      fontSize: 8,
      fontWeight: "600",
      color: c.muted,
      marginTop: 2,
    },
    dow: { fontSize: 13, fontWeight: "600", color: c.ink },
    detail: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 3,
    },
    badge: { paddingHorizontal: 9, paddingVertical: 4, borderRadius: 8 },
    badgeText: { fontSize: 10, fontWeight: "700" },
  });
