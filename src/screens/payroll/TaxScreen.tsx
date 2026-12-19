import { Arcs } from "@/components/Arcs";
import { usePullRefresh } from "@/hooks/usePullRefresh";
import { useMemo } from "react";
import type { ScreenProps } from "@/navigation/types";
import { Pressable, StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { RevealScrollView as ScrollView } from "@/components/Reveal";
import { Ionicons } from "@expo/vector-icons";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { hrisApi } from "@/services/api";
import { useSession } from "@/services/session";
import { BpjsItem } from "@/services/types";
import { angka, rupiah } from "@/utils/currency";
import { Skeleton } from "@/components/Skeleton";
import { useLoad } from "@/hooks/useLoad";
import { ErrorState } from "@/components/ErrorState";
import { useT, getActiveLanguage } from "@/i18n";
import { goBackAnimated } from "@/navigation/navigationBack";

/** 3.7 -> "3,7" · 2 -> "2" */
function percent(n: number) {
  return String(n).replace(".", getActiveLanguage() === "en" ? "." : ",");
}
const BAR_HEIGHT = [44, 60, 38, 96, 50, 64, 42, 72, 55, 48, 68];

export function TaxScreen({ navigation }: ScreenProps) {
  const t = useT();
  const { employee } = useSession();
  const insets = useSafeAreaInsets();
  const summary = useLoad(
    () =>
      employee ? hrisApi.getTaxSummary(employee.id) : Promise.resolve(null),
    employee?.id,
  );
  const tax = summary.data;
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(summary.retry);

  const head = (
    <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
      <Pressable
        style={styles.backBtn}
        onPress={() => goBackAnimated(navigation)}
      >
        <Ionicons name="chevron-back" size={18} color={c.ink} />
      </Pressable>
      <Text style={styles.headerTitle}>{t("tax.judul")}</Text>
    </View>
  );

  if (!tax) {
    if (summary.error) {
      return (
        <View style={styles.container}>
          <Arcs />
          {head}
          <ScrollView
            refreshControl={refreshControl}
            contentContainerStyle={styles.content}
          >
            <ErrorState message={summary.error} onRetry={summary.retry} />
          </ScrollView>
        </View>
      );
    }
    return (
      <View style={styles.container}>
        <Arcs />
        {head}
        <ScrollView
          refreshControl={refreshControl}
          contentContainerStyle={styles.content}
        >
          <View style={styles.darkCard}>
            <Skeleton
              width="54%"
              height={12}
              radius={4}
              color={c.onDark.track}
            />
            <Skeleton
              width="62%"
              height={26}
              radius={8}
              color={c.onDark.track}
              style={{ marginTop: 14 }}
            />
            <View style={styles.chart}>
              {BAR_HEIGHT.map((chartHeight, i) => (
                <View
                  key={i}
                  style={[
                    styles.bar,
                    {
                      height: `${chartHeight}%`,
                      backgroundColor: c.onDark.track,
                    },
                  ]}
                />
              ))}
            </View>
          </View>

          <View style={styles.sheet}>
            <Skeleton width="48%" height={12} radius={4} />
            <View style={{ gap: 13, marginTop: 16 }}>
              {[0, 1, 2, 3].map((i) => (
                <View key={i} style={styles.lineRow}>
                  <Skeleton width="38%" height={11} radius={4} />
                  <Skeleton width="26%" height={11} radius={4} />
                </View>
              ))}
            </View>
          </View>

          <View style={[styles.sheet, { marginTop: 10 }]}>
            <Skeleton width="34%" height={12} radius={4} />
            <View style={{ gap: 16, marginTop: 16 }}>
              {[0, 1, 2].map((i) => (
                <View key={i} style={{ gap: 8 }}>
                  <Skeleton width="56%" height={11} radius={4} />
                  <Skeleton height={8} radius={999} />
                </View>
              ))}
            </View>
          </View>
        </ScrollView>
      </View>
    );
  }

  // YTD dan bulan puncak sama-sama diturunkan dari monthly, jadi tidak
  // mungkin melenceng dari bar yang digambar di bawahnya.
  const ytd = tax.monthly.reduce((a, m) => a + m.amount, 0);
  const maxValue = Math.max(...tax.monthly.map((m) => m.amount), 1);
  const peak = tax.monthly.find((m) => m.amount === maxValue);
  const first = tax.monthly[0]?.monthShort ?? "";
  const lastLocation = tax.monthly[tax.monthly.length - 1]?.monthShort ?? "";

  const baseName = [
    { k: t("tax.penghasilan"), v: angka(tax.grossPay) },
    { k: t("tax.kategoriTer"), v: tax.terCategory },
    {
      k: t("tax.ptkp"),
      v: tax.ptkpAnnual
        ? `${tax.ptkpStatus} · ${t("tax.ptkpTahunan", { x: rupiah(tax.ptkpAnnual) })}`
        : tax.ptkpStatus,
    },
    { k: t("tax.npwp"), v: tax.npwpMasked },
  ];

  return (
    <View style={styles.container}>
      <Arcs />
      {head}

      <ScrollView
        refreshControl={refreshControl}
        contentContainerStyle={styles.content}
      >
        <View style={styles.darkCard}>
          <View style={styles.darkHead}>
            <Text style={styles.darkLabel}>
              {t("tax.terpotong", { y: tax.year })}
            </Text>
            <View style={styles.schemePill}>
              <Text style={styles.schemeText}>{tax.scheme}</Text>
            </View>
          </View>

          <Text style={styles.darkAmount}>{rupiah(ytd)}</Text>

          <View style={styles.chart}>
            {tax.monthly.map((m) => {
              const chartHeight = (m.amount / maxValue) * 100;
              const isOn = m.amount === maxValue;
              return (
                <View
                  key={m.monthShort}
                  style={[
                    styles.bar,
                    {
                      height: `${chartHeight}%`,
                      backgroundColor: isOn
                        ? c.accent
                        : "rgba(36,144,239,0.45)",
                    },
                  ]}
                />
              );
            })}
          </View>

          <Text style={styles.chartNote}>
            {first} — {lastLocation}
            {peak
              ? ` ${t("tax.puncak", { bulan: peak.monthShort })}${tax.peakReason ? ` (${tax.peakReason})` : ""}`
              : ""}
          </Text>
        </View>

        <View style={styles.sheet}>
          <Text style={styles.sheetTitle}>
            {t("tax.dasar", { periode: tax.basePeriod })}
          </Text>
          <View style={styles.lines}>
            {baseName.map((r) => (
              <View key={r.k} style={styles.lineRow}>
                <Text style={styles.lineLabel}>{r.k}</Text>
                <Text style={styles.lineValue}>{r.v}</Text>
              </View>
            ))}
            <View style={styles.divider} />
            <View style={styles.lineRow}>
              <Text style={styles.totalLabel}>{t("tax.bulanIni")}</Text>
              <Text style={styles.totalValue}>{angka(tax.monthTax)}</Text>
            </View>
          </View>
        </View>

        <View style={[styles.sheet, { marginTop: 10 }]}>
          <Text style={styles.sheetTitle}>{t("tax.iuran")}</Text>
          <Text style={styles.sheetDesc}>{t("tax.iuranDesc")}</Text>

          <View style={{ gap: 12, marginTop: 14 }}>
            {tax.bpjs.map((b) => (
              <BpjsRow key={b.label} item={b} />
            ))}

            <View style={styles.legend}>
              <LegendDot color={c.accent} label={t("tax.karyawan")} />
              <LegendDot color={c.info.bg} label={t("tax.perusahaan")} />
            </View>
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

function BpjsRow({ item }: { item: BpjsItem }) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  const total = item.employeePct + item.companyPct;
  const share = total === 0 ? 0 : (item.employeePct / total) * 100;

  return (
    <View>
      <View style={styles.bpjsHead}>
        <Text style={styles.bpjsLabel}>{item.label}</Text>
        <Text style={styles.bpjsPct}>
          {percent(item.employeePct)}% / {percent(item.companyPct)}%
        </Text>
      </View>

      <View style={styles.bpjsTrack}>
        <View
          style={{
            width: `${share}%`,
            backgroundColor: c.accent,
            borderRadius: 4,
          }}
        />
        <View
          style={{
            width: `${100 - share}%`,
            backgroundColor: c.info.bg,
            borderRadius: 4,
          }}
        />
      </View>
    </View>
  );
}

function LegendDot({ color, label }: { color: string; label: string }) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <View style={styles.legendItem}>
      <View style={[styles.legendSwatch, { backgroundColor: color }]} />
      <Text style={styles.legendText}>{label}</Text>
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

    content: { paddingHorizontal: 18, paddingTop: 16, paddingBottom: 170 },

    darkCard: {
      backgroundColor: c.statBg,
      borderRadius: 22,
      padding: 18,
    },
    darkHead: {
      flexDirection: "row",
      justifyContent: "space-between",
      alignItems: "center",
      gap: 10,
    },
    darkLabel: {
      fontSize: 11.5,
      fontWeight: "500",
      color: c.onDark.muted,
    },
    schemePill: {
      paddingHorizontal: 9,
      paddingVertical: 4,
      borderRadius: 8,
      backgroundColor: "rgba(36,144,239,0.2)",
    },
    schemeText: { fontSize: 10, fontWeight: "700", color: c.accentLight },
    darkAmount: {
      fontSize: 30,
      lineHeight: 32,
      fontWeight: "800",
      letterSpacing: -0.9,
      color: "#fff",
      marginTop: 10,
    },

    chart: {
      flexDirection: "row",
      alignItems: "flex-end",
      gap: 3,
      height: 40,
      marginTop: 16,
    },
    bar: { flex: 1, borderRadius: 3 },
    chartNote: {
      fontSize: 10,
      fontWeight: "500",
      color: c.onDark.faint,
      marginTop: 8,
    },

    sheet: {
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 16,
      marginTop: 12,
      shadowColor: "#214F96",
      shadowOffset: { width: 0, height: 4 },
      shadowOpacity: 0.06,
      shadowRadius: 16,
      elevation: 3,
    },
    sheetTitle: { fontSize: 13.5, fontWeight: "700", color: c.ink },
    sheetDesc: {
      fontSize: 11,
      fontWeight: "500",
      color: c.muted,
      lineHeight: 16,
      marginTop: 4,
    },

    lines: { gap: 11, marginTop: 13 },
    lineRow: {
      flexDirection: "row",
      justifyContent: "space-between",
      gap: 12,
    },
    lineLabel: { fontSize: 12.5, fontWeight: "500", color: c.muted },
    lineValue: { fontSize: 12.5, fontWeight: "600", color: c.ink },
    divider: { height: 1, backgroundColor: c.hair },
    totalLabel: { fontSize: 12.5, fontWeight: "700", color: c.ink },
    totalValue: { fontSize: 13, fontWeight: "700", color: c.ink },

    bpjsHead: {
      flexDirection: "row",
      justifyContent: "space-between",
      alignItems: "baseline",
      gap: 10,
    },
    bpjsLabel: { fontSize: 12.5, fontWeight: "600", color: c.ink },
    bpjsPct: { fontSize: 11.5, fontWeight: "600", color: c.muted },
    bpjsTrack: { flexDirection: "row", gap: 4, height: 8, marginTop: 7 },

    legend: { flexDirection: "row", gap: 14, marginTop: 2 },
    legendItem: { flexDirection: "row", alignItems: "center", gap: 6 },
    legendSwatch: { width: 8, height: 8, borderRadius: 3 },
    legendText: { fontSize: 10.5, fontWeight: "500", color: c.muted },
  });
