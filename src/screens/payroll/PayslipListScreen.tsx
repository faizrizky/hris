import { usePullRefresh } from "@/hooks/usePullRefresh";
import { useMemo } from "react";
import { usePagedList } from "@/hooks/usePagedList";
import { searchableText } from "@/utils/searchText";
import { ListSearchBar } from "@/components/ListSearchBar";
import type { ScreenProps } from "@/navigation/types";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { RevealScrollView as ScrollView } from "@/components/Reveal";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import {
  PayslipHero,
  PayslipHistoryCard,
  PayslipLinesCard,
} from "./PayslipCards";
import { PdfButton } from "@/components/PdfButton";
import { Skeleton } from "@/components/Skeleton";
import { ErrorState } from "@/components/ErrorState";
import { useT } from "@/i18n";
import { useTenant } from "@/services/tenant";
import { goBackOrHome } from "@/navigation/navigationBack";
import { usePayslipList } from "@/hooks/usePayslipList";

export function PayslipListScreen({ navigation }: ScreenProps) {
  const { slip, payslips, isPayslipLoading, latest, previous } =
    usePayslipList();
  const t = useT();
  const { punyaFitur } = useTenant();
  const insets = useSafeAreaInsets();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(slip.retry);
  const paged = usePagedList(previous, searchableText);
  return (
    <View style={styles.container}>
      <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
        <Pressable
          style={styles.backBtn}
          onPress={() => goBackOrHome(navigation)}
        >
          <Ionicons name="chevron-back" size={18} color={c.ink} />
        </Pressable>
        <Text style={styles.headerTitle}>{t("pay.judul")}</Text>
        <PdfButton />
      </View>

      {slip.error && !payslips ? (
        <ErrorState message={slip.error} onRetry={slip.retry} />
      ) : null}

      {previous.length > 0 ? (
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
        {isPayslipLoading && (
          <>
            <View style={styles.skelHero}>
              <Skeleton
                width="46%"
                height={11}
                radius={4}
                color={c.onDark.track}
              />
              <Skeleton
                width="68%"
                height={28}
                radius={8}
                color={c.onDark.track}
                style={{ marginTop: 14 }}
              />
              <Skeleton
                width="34%"
                height={10}
                radius={4}
                color={c.onDark.track}
                style={{ marginTop: 14 }}
              />
            </View>

            {[0, 1].map((i) => (
              <View key={i} style={styles.skelCard}>
                <Skeleton width="48%" height={12} radius={4} />
                <View style={{ gap: 13, marginTop: 16 }}>
                  {[0, 1, 2, 3].map((j) => (
                    <View key={j} style={styles.skelRow}>
                      <Skeleton width="42%" height={11} radius={4} />
                      <Skeleton width="26%" height={11} radius={4} />
                    </View>
                  ))}
                </View>
              </View>
            ))}
          </>
        )}

        {latest && (
          <>
            <PayslipHero payslip={latest} />

            <PayslipLinesCard
              title={t("pay.pendapatan")}
              lines={latest.earnings}
              totalLabel={t("pay.bruto")}
              total={latest.grossPay}
            />

            <PayslipLinesCard
              tight
              negative
              title={t("pay.potongan")}
              lines={latest.deductions}
              totalLabel={t("pay.totalPotongan")}
              total={latest.totalDeduction}
              linkLabel={
                punyaFitur("pajak_bpjs") ? t("pay.rincian") : undefined
              }
              onLink={() => navigation.navigate("TaxDetail")}
            />
          </>
        )}

        {previous.length > 0 && (
          <>
            <Text style={styles.sectionTitle}>{t("pay.sebelumnya")}</Text>
            <PayslipHistoryCard paged={paged} />
          </>
        )}
      </ScrollView>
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
      backgroundColor: c.card,
      borderBottomWidth: 1,
      borderBottomColor: c.hair,
    },
    backBtn: {
      width: 36,
      height: 36,
      borderRadius: 12,
      backgroundColor: c.chip,
      alignItems: "center",
      justifyContent: "center",
    },
    headerTitle: {
      flex: 1,
      fontSize: 15,
      fontWeight: "700",
      color: c.ink,
    },

    content: { paddingHorizontal: 18, paddingTop: 16, paddingBottom: 170 },

    skelHero: { backgroundColor: c.statBg, borderRadius: 22, padding: 18 },
    skelCard: {
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 16,
      marginTop: 12,
    },
    skelRow: {
      flexDirection: "row",
      alignItems: "center",
      justifyContent: "space-between",
      gap: 10,
    },

    sectionTitle: {
      fontSize: 14,
      fontWeight: "700",
      color: c.ink,
      marginTop: 20,
      marginBottom: 10,
      marginHorizontal: 2,
    },
  });
