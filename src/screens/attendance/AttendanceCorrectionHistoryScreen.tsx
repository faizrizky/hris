import { Arcs } from "@/components/Arcs";
import { usePullRefresh } from "@/hooks/usePullRefresh";
import { useMemo } from "react";
import { usePagedList } from "@/hooks/usePagedList";
import { searchableText } from "@/utils/searchText";
import { ListSearchBar } from "@/components/ListSearchBar";
import { LoadMoreButton } from "@/components/LoadMoreButton";
import type { ScreenProps } from "@/navigation/types";
import { Pressable, StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { RevealFlatList as FlatList } from "@/components/Reveal";
import { Ionicons } from "@expo/vector-icons";
import { ErrorState } from "@/components/ErrorState";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Palette, primaryButtonStyle } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { StatusBadge } from "@/components/StatusBadge";
import { LineIcon } from "@/components/LineIcon";
import { Skeleton } from "@/components/Skeleton";
import { ICON } from "@/constants/icons";
import { AttendanceRequestedStatus } from "@/services/types";
import {
  CORRECTION_STATUS_LABEL as STATUS_LABEL,
  CORRECTION_STATUS_TONE as STATUS_TONE,
} from "@/constants/statusLabels";
import { splitReason } from "@/utils/correctionReason";
import { getShortMonth, getWeekdayName, formatNumericDate } from "@/utils/date";
import { getCorrectionKindName } from "./CorrectionCards";
import { useT } from "@/i18n";
import { AttachmentList } from "@/screens/leave/AttachmentList";
import type { TranslationKey } from "@/i18n/id";
import { EmptyState } from "@/components/EmptyState";
import { goBackAnimated } from "@/navigation/navigationBack";
import {
  useAttendanceCorrectionHistory,
  Filter,
} from "@/hooks/useAttendanceCorrectionHistory";

const CHIPS: { key: Filter; label: TranslationKey }[] = [
  { key: "semua", label: "kor.semua" },
  { key: "pending", label: "st.menunggu" },
  { key: "approved", label: "st.disetujui" },
  { key: "rejected", label: "st.ditolak" },
];

export function AttendanceCorrectionHistoryScreen({ navigation }: ScreenProps) {
  const {
    correction,
    records,
    filter,
    setFilter,
    openId,
    setOpenId,
    isLoadingCorrections,
    countBy,
    pending,
    approved,
    rejected,
    total,
    filtered,
  } = useAttendanceCorrectionHistory();
  const t = useT();
  const insets = useSafeAreaInsets();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(correction.retry);

  // useLoad memuat ulang tiap layar kembali fokus, jadi koreksi yang baru
  // dikirim langsung muncul.
  const paged = usePagedList(filtered, searchableText);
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
        <Text style={styles.headerTitle}>{t("kor.hJudul")}</Text>
        <View style={{ flex: 1 }} />
        <Pressable
          style={styles.addBtn}
          onPress={() => navigation.navigate("AttendanceCorrection")}
        >
          <LineIcon d={ICON.plus} color="#fff" size={13} />
          <Text style={styles.addText}>{t("kor.ajukan")}</Text>
        </Pressable>
      </View>

      <View style={styles.chipRow}>
        {CHIPS.map((c) => {
          const isOn = filter === c.key;
          const n =
            c.key === "semua"
              ? total
              : countBy(c.key as AttendanceRequestedStatus);
          return (
            <Pressable
              key={c.key}
              onPress={() => setFilter(c.key)}
              style={[styles.chip, isOn && styles.chipOn]}
            >
              <Text style={[styles.chipText, isOn && styles.chipTextOn]}>
                {t(c.label)}
                {n > 0 ? ` ${n}` : ""}
              </Text>
            </Pressable>
          );
        })}
      </View>

      {paged.matchedCount > 0 || paged.isSearching ? (
        <ListSearchBar
          inset
          value={paged.query}
          onChangeText={paged.changeQuery}
        />
      ) : null}
      <FlatList
        refreshControl={refreshControl}
        data={paged.visibleItems}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        ListHeaderComponent={
          <>
            {total > 0 ? (
              <View style={styles.recapCard}>
                <Text style={styles.recapLabel}>{t("kor.ringkasan")}</Text>

                <View style={styles.recapRow}>
                  <Recap
                    value={pending}
                    label={t("st.menunggu")}
                    color={c.warn.ink}
                  />
                  <Recap
                    value={approved}
                    label={t("st.disetujui")}
                    color={c.ok.ink}
                  />
                  <Recap
                    value={rejected}
                    label={t("st.ditolak")}
                    color={c.bad.ink}
                  />
                </View>

                <View style={styles.bar}>
                  {approved > 0 && (
                    <View
                      style={{ flex: approved, backgroundColor: c.ok.ink }}
                    />
                  )}
                  {pending > 0 && (
                    <View
                      style={{ flex: pending, backgroundColor: c.warn.ink }}
                    />
                  )}
                  {rejected > 0 && (
                    <View
                      style={{ flex: rejected, backgroundColor: c.bad.ink }}
                    />
                  )}
                </View>

                <Text style={styles.recapNote}>
                  {pending > 0
                    ? t("kor.masihMenunggu", { n: pending })
                    : t("kor.semuaPutus")}
                </Text>
              </View>
            ) : null}
          </>
        }
        ListFooterComponent={
          paged.hasMore ? (
            <LoadMoreButton
              remainingCount={paged.remainingCount}
              onPress={paged.loadMore}
            />
          ) : null
        }
        ListEmptyComponent={
          correction.error && !records ? (
            <ErrorState message={correction.error} onRetry={correction.retry} />
          ) : isLoadingCorrections ? (
            <>
              {[0, 1, 2].map((i) => (
                <View key={i} style={styles.skelRow}>
                  <Skeleton width={40} height={40} radius={13} />
                  <View style={{ flex: 1, minWidth: 0, gap: 7 }}>
                    <Skeleton width="48%" height={12} radius={4} />
                    <Skeleton width="80%" height={10} radius={4} />
                  </View>
                  <Skeleton width={58} height={20} radius={8} />
                </View>
              ))}
            </>
          ) : (
            <EmptyState
              icon={ICON.fileCheck}
              height={300}
              title={total === 0 ? t("kor.kosongJudul") : t("kor.tidakCocok")}
              text={total === 0 ? t("kor.kosongIsi") : t("kor.gantiFilter")}
            >
              {total === 0 && (
                <Pressable
                  style={styles.emptyBtn}
                  onPress={() => navigation.navigate("AttendanceCorrection")}
                >
                  <Text style={styles.emptyBtnText}>
                    {t("kor.ajukanKoreksi")}
                  </Text>
                </Pressable>
              )}
            </EmptyState>
          )
        }
        renderItem={({ item }) => {
          const { kind, note } = splitReason(item.reason);
          const isOpen = openId === item.id;

          return (
            <Pressable
              style={styles.row}
              onPress={() => setOpenId(isOpen ? null : item.id)}
            >
              <View style={styles.rowTop}>
                <View style={styles.dateChip}>
                  <Text style={styles.dateDay}>
                    {formatNumericDate(item.date)}
                  </Text>
                  <Text style={styles.dateMonth}>
                    {getShortMonth(item.date)}
                  </Text>
                </View>

                <View style={{ flex: 1, minWidth: 0 }}>
                  <Text style={styles.rowTitle} numberOfLines={1}>
                    {getCorrectionKindName(kind)}
                  </Text>
                  <Text style={styles.rowDetail}>
                    {getWeekdayName(item.date)} · {item.requestedCheckIn} –{" "}
                    {item.requestedCheckOut}
                  </Text>
                </View>

                <StatusBadge
                  label={STATUS_LABEL[item.status]}
                  tone={STATUS_TONE[item.status]}
                  variant="compact"
                />
                <Ionicons
                  name={isOpen ? "chevron-up" : "chevron-down"}
                  size={14}
                  color={c.mutedLabel}
                />
              </View>

              {isOpen && (
                <View style={styles.rowBody}>
                  <Text style={styles.bodyLabel}>{t("kor.penjelasan")}</Text>
                  <Text style={styles.bodyText}>{note || "—"}</Text>

                  <Text style={[styles.bodyLabel, { marginTop: 11 }]}>
                    {t("kor.dokErp")}
                  </Text>
                  <Text style={styles.bodyDoc}>
                    Attendance Request · HR-ATR-{item.id}
                  </Text>
                  <AttachmentList items={item.attachments} />
                </View>
              )}
            </Pressable>
          );
        }}
      />
    </View>
  );
}

function Recap({
  value,
  label,
  color,
}: {
  value: number;
  label: string;
  color: string;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <View style={{ flex: 1 }}>
      <Text style={[styles.recapValue, { color }]}>{value}</Text>
      <Text style={styles.recapCaption}>{label}</Text>
    </View>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    skelRow: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 20,
      padding: 14,
      marginBottom: 10,
    },
    container: { flex: 1, backgroundColor: c.bg },

    header: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      paddingHorizontal: 20,
      paddingBottom: 16,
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
    addBtn: {
      ...primaryButtonStyle(c),
      flexDirection: "row",
      alignItems: "center",
      gap: 6,
      paddingHorizontal: 14,
      paddingVertical: 8,
      borderRadius: 12,
      backgroundColor: c.accent,
    },
    addText: { fontSize: 11.5, fontWeight: "600", color: c.card },

    chipRow: {
      flexDirection: "row",
      gap: 7,
      paddingHorizontal: 18,
      paddingBottom: 14,
    },
    chip: {
      paddingHorizontal: 14,
      paddingVertical: 9,
      borderRadius: 999,
      backgroundColor: c.chip,
    },
    chipOn: { backgroundColor: c.accent },
    chipText: { fontSize: 12, fontWeight: "600", color: c.muted },
    chipTextOn: { color: c.card },

    list: { paddingHorizontal: 18, paddingBottom: 170 },

    recapCard: {
      borderRadius: 20,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      padding: 16,
      marginBottom: 14,
    },
    recapLabel: { fontSize: 11, fontWeight: "500", color: c.muted },
    recapRow: { flexDirection: "row", gap: 12, marginTop: 10 },
    recapValue: { fontSize: 20, lineHeight: 21, fontWeight: "800" },
    recapCaption: {
      fontSize: 10,
      fontWeight: "500",
      color: c.muted,
      marginTop: 4,
    },
    bar: {
      flexDirection: "row",
      height: 6,
      borderRadius: 3,
      overflow: "hidden",
      backgroundColor: c.track,
      marginTop: 14,
    },
    recapNote: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 10,
    },

    row: {
      borderRadius: 18,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      paddingVertical: 14,
      paddingHorizontal: 15,
      marginBottom: 10,
    },
    rowTop: { flexDirection: "row", alignItems: "center", gap: 10 },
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
    rowTitle: { fontSize: 13, fontWeight: "700", color: c.ink },
    rowDetail: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 3,
    },

    rowBody: {
      marginTop: 13,
      paddingTop: 13,
      borderTopWidth: 1,
      borderTopColor: c.hair,
    },
    bodyLabel: {
      fontSize: 10,
      fontWeight: "600",
      letterSpacing: 0.6,
      textTransform: "uppercase",
      color: c.mutedLabel,
    },
    bodyText: {
      fontSize: 11.5,
      fontWeight: "500",
      color: c.ink,
      lineHeight: 17,
      marginTop: 5,
    },
    bodyDoc: {
      fontSize: 11,
      fontWeight: "700",
      color: c.accent,
      marginTop: 5,
    },

    emptyCard: {
      alignItems: "center",
      borderRadius: 22,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      paddingVertical: 32,
      paddingHorizontal: 24,
    },
    emptyIcon: {
      width: 52,
      height: 52,
      borderRadius: 17,
      backgroundColor: c.chip,
      alignItems: "center",
      justifyContent: "center",
    },
    emptyTitle: {
      fontSize: 13.5,
      fontWeight: "700",
      color: c.ink,
      marginTop: 14,
    },
    emptyText: {
      fontSize: 11.5,
      fontWeight: "500",
      color: c.muted,
      lineHeight: 17,
      textAlign: "center",
      marginTop: 6,
    },
    emptyBtn: {
      ...primaryButtonStyle(c),
      paddingHorizontal: 20,
      paddingVertical: 11,
      borderRadius: 12,
      backgroundColor: c.accent,
      marginTop: 16,
    },
    emptyBtnText: { fontSize: 12.5, fontWeight: "700", color: "#fff" },
  });
