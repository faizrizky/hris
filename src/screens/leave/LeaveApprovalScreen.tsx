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
import { StatusBadge } from "@/components/StatusBadge";
import { Skeleton } from "@/components/Skeleton";
import { Palette, primaryButtonStyle } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { LEAVE_TYPE_LABEL, LEAVE_TYPE_TONE } from "@/constants/statusLabels";
import { useSession } from "@/services/session";
import { ErrorState } from "@/components/ErrorState";
import { useT } from "@/i18n";
import { useWebMenu } from "@/services/webMenu";
import { AttachmentList } from "./AttachmentList";
import { EmptyState } from "@/components/EmptyState";
import { ICON } from "@/constants/icons";
import { goBackOrHome } from "@/navigation/navigationBack";
import { useLeaveApproval } from "@/hooks/useLeaveApproval";

// Layar ini cuma di-mount untuk role mss/hr (lihat RootNavigator).
export function LeaveApprovalScreen({ navigation }: ScreenProps) {
  const {
    items,
    isBusy,
    triggerRef,
    errorMessage,
    pendingData: dataCount,
    pendingDocs: docsCount,
    load,
    decide,
    approveAll,
  } = useLeaveApproval();
  const { canOpen } = useWebMenu();
  const pendingData = canOpen("ProfileChangeReview") ? dataCount : 0;
  const pendingDocs = canOpen("DocumentReview") ? docsCount : 0;
  const { employee } = useSession();
  const insets = useSafeAreaInsets();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(load);
  // Dialog konfirmasi tumbuh dari tombol ini, seperti dialog Keluar.
  const t = useT();
  // Dimuat ulang tiap layar mendapat fokus, supaya pengajuan baru langsung masuk.
  const paged = usePagedList(items ?? [], searchableText);
  if (!employee) return null;

  const isLoading = items === null;
  const pending = (items ?? []).filter((r) => r.decision === null).length;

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

        <View style={{ flex: 1, minWidth: 0 }}>
          <Text style={styles.headerTitle}>{t("ap.judul")}</Text>
          <Text style={styles.headerSub}>
            {isLoading
              ? t("umum.memuat")
              : pending > 0
                ? t("ap.menunggu", { n: pending })
                : t("ap.semuaDiproses")}
          </Text>
        </View>

        {pending > 0 && (
          <Pressable
            ref={triggerRef}
            style={styles.approveAll}
            onPress={approveAll}
            disabled={isBusy}
          >
            <Text style={styles.approveAllText}>
              {isBusy ? t("umum.memproses") : t("ap.setujuiSemua")}
            </Text>
          </Pressable>
        )}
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
            {pendingData + pendingDocs > 0 ? (
              <View>
                {pendingDocs > 0 ? (
                  <Pressable
                    style={styles.dataCard}
                    onPress={() => navigation.navigate("DocumentReview")}
                  >
                    <View style={styles.dataIcon}>
                      <Ionicons
                        name="document-text"
                        size={18}
                        color={c.purple.ink}
                      />
                    </View>
                    <View style={{ flex: 1, minWidth: 0 }}>
                      <Text style={styles.dataTitle}>
                        {t("ap.dokMenunggu", { n: pendingDocs })}
                      </Text>
                      <Text style={styles.dataSub}>{t("ap.dokSub")}</Text>
                    </View>
                    <Ionicons
                      name="chevron-forward"
                      size={16}
                      color={c.mutedLabel}
                    />
                  </Pressable>
                ) : null}
                {pendingData > 0 ? (
                  <Pressable
                    style={styles.dataCard}
                    onPress={() => navigation.navigate("ProfileChangeReview")}
                  >
                    <View style={styles.dataIcon}>
                      <Ionicons name="person" size={18} color={c.purple.ink} />
                    </View>
                    <View style={{ flex: 1, minWidth: 0 }}>
                      <Text style={styles.dataTitle}>
                        {t("ap.dataMenunggu", { n: pendingData })}
                      </Text>
                      <Text style={styles.dataSub}>{t("ap.dataSub")}</Text>
                    </View>
                    <Ionicons
                      name="chevron-forward"
                      size={16}
                      color={c.mutedLabel}
                    />
                  </Pressable>
                ) : null}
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
          errorMessage && items === null ? (
            <ErrorState message={errorMessage} onRetry={load} />
          ) : isLoading ? (
            <ApprovalCardSkeleton />
          ) : pendingData + pendingDocs > 0 ? null : (
            <EmptyState icon={ICON.approval} title={t("ap.kosong")} />
          )
        }
        renderItem={({ item }) => {
          const tone = LEAVE_TYPE_TONE[item.type];
          return (
            <View style={styles.card}>
              <View style={styles.topRow}>
                <View style={[styles.avatar, { backgroundColor: c[tone].bg }]}>
                  <Text style={[styles.avatarText, { color: c[tone].ink }]}>
                    {item.employeeInitials}
                  </Text>
                </View>

                <View style={{ flex: 1, minWidth: 0 }}>
                  <Text style={styles.name}>{item.employeeName}</Text>
                  <Text style={styles.jobTitle}>{item.employeeJobTitle}</Text>
                </View>

                <StatusBadge
                  label={LEAVE_TYPE_LABEL[item.type]}
                  tone={tone}
                  variant="compact"
                />
              </View>

              <View style={styles.detailBox}>
                <Text style={styles.detail}>{item.label}</Text>
                <Text style={styles.reason}>{item.reason}</Text>
                <AttachmentList items={item.attachments} />
                <View style={styles.metaRow}>
                  <Text style={styles.stage}>{item.stage}</Text>
                  <Text style={styles.quota}>
                    {t("ap.sisaKuota", { q: item.quota })}
                  </Text>
                </View>
              </View>

              {item.decision === null ? (
                <View style={styles.actions}>
                  <Pressable
                    style={styles.rejectBtn}
                    onPress={() => decide(item.id, "reject")}
                  >
                    <Text style={styles.rejectText}>{t("ap.tolak")}</Text>
                  </Pressable>
                  <Pressable
                    style={styles.approveBtn}
                    onPress={() => decide(item.id, "approve")}
                  >
                    <Text style={styles.approveText}>{t("ap.setujui")}</Text>
                  </Pressable>
                </View>
              ) : (
                <View
                  style={[
                    styles.result,
                    {
                      backgroundColor:
                        item.decision === "approve" ? c.ok.bg : c.bad.bg,
                    },
                  ]}
                >
                  <Text
                    style={[
                      styles.resultText,
                      {
                        color:
                          item.decision === "approve" ? c.ok.ink : c.bad.ink,
                      },
                    ]}
                  >
                    {item.decision === "approve"
                      ? t("ap.sudahDisetujui")
                      : t("ap.sudahDitolak")}
                  </Text>
                </View>
              )}
            </View>
          );
        }}
      />
    </View>
  );
}
function ApprovalCardSkeleton() {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <>
      {[0, 1].map((i) => (
        <View key={i} style={styles.card}>
          <View style={styles.topRow}>
            <Skeleton width={40} height={40} radius={14} />
            <View style={{ flex: 1, minWidth: 0, gap: 7 }}>
              <Skeleton width="54%" height={12} radius={4} />
              <Skeleton width="38%" height={10} radius={4} />
            </View>
            <Skeleton width={58} height={20} radius={8} />
          </View>

          <View style={[styles.detailBox, { gap: 8 }]}>
            <Skeleton width="62%" height={11} radius={4} />
            <Skeleton width="90%" height={10} radius={4} />
            <Skeleton width="44%" height={9} radius={4} />
          </View>

          <View style={styles.actions}>
            <Skeleton style={{ flex: 1 }} height={41} radius={13} />
            <Skeleton style={{ flex: 2 }} height={41} radius={13} />
          </View>
        </View>
      ))}
    </>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    dataCard: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 14,
      marginBottom: 12,
    },
    dataIcon: {
      width: 40,
      height: 40,
      borderRadius: 14,
      backgroundColor: c.purple.bg,
      alignItems: "center",
      justifyContent: "center",
    },
    dataTitle: { fontSize: 13, fontWeight: "700", color: c.ink },
    dataSub: { fontSize: 11, fontWeight: "500", color: c.muted, marginTop: 2 },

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
    approveAll: {
      ...primaryButtonStyle(c),
      paddingHorizontal: 14,
      paddingVertical: 9,
      borderRadius: 12,
      backgroundColor: c.accent,
    },
    approveAllText: { fontSize: 11.5, fontWeight: "600", color: "#fff" },

    content: { paddingHorizontal: 18, paddingTop: 4, paddingBottom: 170 },
    empty: { fontSize: 13, color: c.muted, marginHorizontal: 2 },

    card: {
      borderRadius: 20,
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.panelBorder,
      padding: 15,
      marginBottom: 11,
    },
    topRow: { flexDirection: "row", alignItems: "center", gap: 11 },
    avatar: {
      width: 40,
      height: 40,
      borderRadius: 14,
      alignItems: "center",
      justifyContent: "center",
    },
    avatarText: { fontSize: 12.5, fontWeight: "700" },
    name: { fontSize: 13.5, fontWeight: "600", color: c.ink },
    jobTitle: {
      fontSize: 11,
      fontWeight: "500",
      color: c.muted,
      marginTop: 3,
    },

    detailBox: {
      marginTop: 12,
      borderRadius: 14,
      backgroundColor: c.chip,
      paddingHorizontal: 13,
      paddingVertical: 12,
    },
    detail: { fontSize: 12.5, fontWeight: "600", color: c.ink },
    reason: {
      fontSize: 11,
      lineHeight: 16.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 5,
    },
    metaRow: {
      flexDirection: "row",
      alignItems: "center",
      gap: 7,
      marginTop: 9,
    },
    stage: { fontSize: 10, fontWeight: "600", color: c.info.ink },
    quota: { fontSize: 10, fontWeight: "500", color: c.mutedLabel },

    actions: { flexDirection: "row", gap: 9, marginTop: 12 },
    rejectBtn: {
      flex: 1,
      paddingVertical: 12,
      borderRadius: 12,
      backgroundColor: c.bad.bg,
      alignItems: "center",
    },
    rejectText: { fontSize: 12.5, fontWeight: "700", color: c.bad.ink },
    approveBtn: {
      ...primaryButtonStyle(c),
      flex: 2,
      paddingVertical: 12,
      borderRadius: 12,
      backgroundColor: c.accent,
      alignItems: "center",
    },
    approveText: { fontSize: 12.5, fontWeight: "700", color: "#fff" },

    result: {
      marginTop: 12,
      paddingVertical: 11,
      borderRadius: 13,
      alignItems: "center",
    },
    resultText: { fontSize: 12, fontWeight: "700" },
  });
