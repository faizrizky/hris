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
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { ICON } from "@/constants/icons";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { useSession } from "@/services/session";
import { ErrorState } from "@/components/ErrorState";
import { useT } from "@/i18n";
import { useWebMenu } from "@/services/webMenu";
import { EmptyState } from "@/components/EmptyState";
import { goBackOrHome } from "@/navigation/navigationBack";
import { useLeaveList } from "@/hooks/useLeaveList";
import {
  LeaveBalanceCard,
  LeaveRequestCard,
  RequestCardSkeleton,
} from "./LeaveCards";

export function LeaveListScreen({ navigation }: ScreenProps) {
  const { canOpen } = useWebMenu();
  const { balances, requests, errorMessage, retryLoad } = useLeaveList();
  const { employee } = useSession();
  const insets = useSafeAreaInsets();
  const c = useTheme();
  const t = useT();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(retryLoad);
  const paged = usePagedList(requests ?? [], searchableText);
  if (!employee) return null;

  const isLoading = balances === null || requests === null;

  return (
    <View style={styles.container}>
      <Arcs />
      <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
        <Pressable
          style={styles.backBtn}
          onPress={() => goBackOrHome(navigation)}
        >
          <Ionicons name="chevron-back" size={18} color={c.ink} />
        </Pressable>
        <Text style={styles.headerTitle}>{t("cl.judul")}</Text>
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
        contentContainerStyle={styles.content}
        ListHeaderComponent={
          <>
            <>
              {canOpen("LeaveRequest", "cuti") && (
                <>
                  <LeaveBalanceCard balances={balances} isLoading={isLoading} />

                  <View style={styles.actionGrid}>
                    <Pressable
                      style={styles.actionCard}
                      onPress={() =>
                        navigation.navigate("LeaveRequest", {
                          kind: "cuti",
                          n: Date.now(),
                        })
                      }
                    >
                      <Ionicons
                        name="add-circle-outline"
                        size={20}
                        color="#fff"
                      />
                      <Text style={styles.actionTitle}>
                        {t("cl.ajukanCuti")}
                      </Text>
                    </Pressable>
                  </View>
                </>
              )}
              <Text style={styles.sectionTitle}>{t("cl.pengajuanSaya")}</Text>
            </>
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
          errorMessage && !requests ? (
            <ErrorState message={errorMessage} onRetry={retryLoad} />
          ) : isLoading ? (
            <RequestCardSkeleton />
          ) : (
            <EmptyState icon={ICON.leave} height={240} title={t("cl.kosong")} />
          )
        }
        renderItem={({ item }) => <LeaveRequestCard item={item} />}
      />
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
      paddingBottom: 6,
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
    actionCard: {
      flex: 1,
      flexDirection: "row",
      gap: 8,
      alignItems: "center",
      justifyContent: "center",
      height: 48,
      borderRadius: 12,
      backgroundColor: c.accent,
    },
    actionTitle: { fontSize: 14.5, fontWeight: "700", color: "#fff" },
    actionGrid: { flexDirection: "row", gap: 10, marginTop: 12 },
    sectionTitle: {
      fontSize: 14,
      fontWeight: "700",
      color: c.ink,
      marginTop: 20,
      marginBottom: 10,
      marginHorizontal: 2,
    },
  });
