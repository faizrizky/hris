import { usePullRefresh } from "@/hooks/usePullRefresh";
import React, { useMemo } from "react";
import { IconBox } from "@/components/IconBox";
import type { ScreenProps } from "@/navigation/types";
import { Animated, Pressable, StyleSheet, Switch, View } from "react-native";
import { Text } from "@/components/Text";
import { RevealScrollView as ScrollView } from "@/components/Reveal";
import { LinearGradient } from "expo-linear-gradient";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { RadialGlow } from "@/components/RadialGlow";
import { Arcs } from "@/components/Arcs";
import { useTenant } from "@/services/tenant";
import { useWebMenu } from "@/services/webMenu";
import { Skeleton } from "@/components/Skeleton";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { yearsSince } from "@/utils/date";
import { signOutSafely, useSession } from "@/services/session";
import { useConfirm } from "@/components/ConfirmDialog";
import { useT } from "@/i18n";
import { LanguagePicker } from "@/components/LanguagePicker";
import { TourTarget } from "@/components/TourTarget";
import { useProfile } from "@/hooks/useProfile";

export function ProfileScreen({ navigation }: ScreenProps) {
  const {
    reload,
    balances,
    isPushOn,
    setIsPushOn,
    mode,
    toggle,
    exitRef,
    photo,
    photoAppear,
    revealPhoto,
  } = useProfile();
  const { employee, setEmployee } = useSession();
  const insets = useSafeAreaInsets();
  const t = useT();
  const { punyaFitur } = useTenant();
  const { canOpen } = useWebMenu();
  const hasDocs = punyaFitur("dokumen") && canOpen("ProfileDocs");
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const refreshControl = usePullRefresh(reload);
  const confirm = useConfirm();
  // Foto memudar masuk sambil sedikit mengecil, selaras animasi halaman lain.
  if (!employee) return null;

  const leave = (balances ?? []).find((b) => b.type === "cuti");

  return (
    <View style={styles.container}>
      {photo ? (
        <View style={[styles.photoHero, { height: 340 + insets.top }]}>
          <Animated.Image
            source={{ uri: photo }}
            onLoad={revealPhoto}
            style={[
              StyleSheet.absoluteFill,
              {
                opacity: photoAppear,
                transform: [
                  {
                    scale: photoAppear.interpolate({
                      inputRange: [0, 1],
                      outputRange: [1.06, 1],
                    }),
                  },
                ],
              },
            ]}
          />
          <LinearGradient
            colors={["transparent", c.statBg]}
            locations={[0.35, 0.95]}
            style={StyleSheet.absoluteFill}
          />
          <RadialGlow
            size={260}
            color={c.glowHeader}
            bottom={-120}
            left={-80}
          />
          <View style={styles.photoInfo}>
            <View style={{ flex: 1, minWidth: 0 }}>
              <Text style={styles.photoName} numberOfLines={2}>
                {employee.fullName}
              </Text>
              <View style={styles.photoMeta}>
                <Text style={styles.photoRole} numberOfLines={1}>
                  {employee.jobTitle} · {employee.department}
                </Text>
              </View>
              <View style={styles.nikPill}>
                <Text style={styles.nikPillText}>{employee.nik}</Text>
              </View>
            </View>
            <Pressable
              style={styles.roundBtn}
              onPress={() => navigation.navigate("ProfilePhoto")}
              hitSlop={6}
            >
              <Ionicons name="camera-outline" size={20} color="#fff" />
            </Pressable>
          </View>
        </View>
      ) : (
        <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
          <Arcs />

          <View style={styles.identityRow}>
            <LinearGradient
              colors={[c.accent, c.accent2]}
              start={{ x: 0, y: 0 }}
              end={{ x: 1, y: 1 }}
              style={styles.avatar}
            >
              <Text style={styles.avatarText}>{employee.avatarInitials}</Text>
            </LinearGradient>

            <View style={{ flex: 1, minWidth: 0 }}>
              <Text style={styles.name}>{employee.fullName}</Text>
              <Text style={styles.role}>
                {employee.jobTitle} · {employee.department}
              </Text>
              <Text style={styles.empId}>{employee.nik}</Text>
            </View>
          </View>
        </View>
      )}

      <ScrollView
        refreshControl={refreshControl}
        style={styles.body}
        contentContainerStyle={styles.content}
      >
        <View style={styles.statCard}>
          <Stat
            value={`${yearsSince(employee.joinDate)} ${t("profil.th")}`}
            label={t("profil.masaKerja")}
          />
          {canOpen("LeaveRequest", "cuti") && (
            <>
              <View style={styles.statDivider} />
              <Stat
                value={`${leave?.remaining ?? "–"}`}
                label={t("profil.sisaCuti")}
                isLoading={balances === null}
              />
            </>
          )}
          {canOpen("Appraisal") && (
            <>
              <View style={styles.statDivider} />
              <Stat
                value={employee.kpiScore.toFixed(1).replace(".", ",")}
                label={t("profil.skorKpi")}
              />
            </>
          )}
        </View>

        <SectionLabel title={t("profil.secAkun")} icon="person-outline" />
        <TourTarget id="p.data">
          <View style={styles.menuCard}>
            <MenuRow
              iconBg={c.info.bg}
              ink={c.info.ink}
              icon="person-outline"
              title={t("profil.dataPribadi")}
              subtitle={t("profil.dataPribadiSub")}
              onPress={() => navigation.navigate("ProfileData")}
              isLast={!hasDocs}
            />
            {hasDocs && (
              <MenuRow
                iconBg={c.ok.bg}
                ink={c.ok.ink}
                icon="document-text-outline"
                title={t("profil.dokumen")}
                subtitle={t("profil.dokumenSub")}
                onPress={() => navigation.navigate("ProfileDocs")}
                isLast
              />
            )}
          </View>
        </TourTarget>

        <SectionLabel
          title={t("profil.secPengaturan")}
          icon="settings-outline"
        />
        <TourTarget id="k.pengaturan">
          <View style={styles.menuCard}>
            <MenuRow
              iconBg={c.purple.bg}
              ink={c.purple.ink}
              icon="shield-checkmark-outline"
              title={t("profil.keamanan")}
              subtitle={t("profil.keamananSub")}
              onPress={() => navigation.navigate("ProfileSecurity")}
            />
            <MenuRow
              iconBg={c.warn.bg}
              ink={c.warn.ink}
              icon="notifications-outline"
              title={t("profil.push")}
              subtitle={t("profil.pushSub")}
              trailing={
                <Switch
                  value={isPushOn}
                  onValueChange={setIsPushOn}
                  trackColor={{ false: c.track, true: c.accent }}
                  thumbColor="#fff"
                />
              }
            />
            <MenuRow
              iconBg={c.info.bg}
              ink={c.info.ink}
              icon="moon-outline"
              title={t("profil.modeGelap")}
              subtitle={
                mode === "dark"
                  ? t("profil.modeGelapAktif")
                  : t("profil.modeGelapIkuti")
              }
              trailing={
                <Switch
                  value={mode === "dark"}
                  onValueChange={toggle}
                  trackColor={{ false: c.track, true: c.accent }}
                  thumbColor="#fff"
                />
              }
            />
            <MenuRow
              iconBg={c.ok.bg}
              ink={c.ok.ink}
              icon="language-outline"
              title={t("profil.bahasa")}
              subtitle={t("profil.bahasaSub")}
              trailing={<LanguagePicker />}
            />
            <MenuRow
              iconBg={c.info.bg}
              ink={c.info.ink}
              icon="sparkles-outline"
              title={t("profil.tutorial")}
              subtitle={t("profil.tutorialSub")}
              onPress={() => navigation.navigate("Tutorial")}
              isLast
            />
          </View>
        </TourTarget>

        <Pressable
          ref={exitRef}
          style={styles.logout}
          onPress={async () => {
            const isConfirmed = await confirm({
              title: t("profil.keluarJudul"),
              message: t("profil.keluarPesan"),
              tone: "bad",
              confirmText: t("umum.keluar"),
              cancelText: t("umum.batal"),
              from: exitRef,
              fromColor: c.bad.bg,
              fromTextColor: c.bad.ink,
              fromLabel: t("umum.keluar"),
              fromRadius: 22,
            });
            if (!isConfirmed) return;
            await signOutSafely();
            setEmployee(null);
          }}
        >
          <Text style={styles.logoutText}>{t("umum.keluar")}</Text>
        </Pressable>
      </ScrollView>
    </View>
  );
}

function SectionLabel({
  title,
  icon,
}: {
  title: string;
  icon: keyof typeof Ionicons.glyphMap;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <View style={styles.sectionLabelRow}>
      <Text style={styles.sectionLabel}>{title}</Text>
      <Ionicons name={icon} size={18} color={c.mutedLabel} />
    </View>
  );
}

function Stat({
  value,
  label,
  isLoading,
}: {
  value: string;
  label: string;
  isLoading?: boolean;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  return (
    <View style={styles.stat}>
      {isLoading ? (
        <Skeleton width={34} height={17} radius={5} />
      ) : (
        <Text style={styles.statValue}>{value}</Text>
      )}
      <Text style={styles.statLabel}>{label}</Text>
    </View>
  );
}

function MenuRow({
  ink,
  icon,
  title,
  subtitle,
  trailing,
  isLast,
  onPress,
}: {
  iconBg: string;
  ink: string;
  icon: keyof typeof Ionicons.glyphMap;
  title: string;
  subtitle: string;
  trailing?: React.ReactNode;
  isLast?: boolean;
  onPress?: () => void;
}) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  return (
    <Pressable
      style={[styles.menuRow, !isLast && styles.menuDivider]}
      onPress={onPress}
    >
      <IconBox icon={icon} color={ink} />

      <View style={{ flex: 1, minWidth: 0 }}>
        <Text style={styles.menuTitle}>{title}</Text>
        <Text style={styles.menuSub}>{subtitle}</Text>
      </View>

      {trailing ?? (
        <Ionicons name="chevron-forward" size={16} color={c.mutedLabel} />
      )}
    </Pressable>
  );
}
const makeStyles = (c: Palette) =>
  StyleSheet.create({
    container: { flex: 1, backgroundColor: c.bg },

    header: {
      paddingHorizontal: 20,
      paddingBottom: 44,
    },
    photoHero: {
      backgroundColor: c.statBg,
      borderBottomLeftRadius: 28,
      borderBottomRightRadius: 28,
      overflow: "hidden",
      justifyContent: "flex-end",
    },
    photoInfo: {
      flexDirection: "row",
      alignItems: "flex-end",
      gap: 12,
      paddingHorizontal: 20,
      paddingBottom: 46,
    },
    photoName: {
      fontSize: 26,
      lineHeight: 31,
      fontWeight: "800",
      letterSpacing: -0.5,
      color: "#fff",
    },
    photoMeta: { flexDirection: "row", alignItems: "center", gap: 8 },
    nikPill: {
      alignSelf: "flex-start",
      marginTop: 10,
      paddingHorizontal: 10,
      paddingVertical: 5,
      borderRadius: 999,
      backgroundColor: c.onDark.pill,
    },
    nikPillText: { fontSize: 10.5, fontWeight: "700", color: c.accentLight },
    roundBtn: {
      width: 46,
      height: 46,
      borderRadius: 23,
      backgroundColor: c.onDark.pill,
      borderWidth: 1,
      borderColor: "rgba(255,255,255,0.22)",
      alignItems: "center",
      justifyContent: "center",
    },
    identityRow: { flexDirection: "row", alignItems: "center", gap: 14 },
    avatar: {
      width: 66,
      height: 66,
      borderRadius: 22,
      alignItems: "center",
      justifyContent: "center",
    },
    avatarText: { fontSize: 22, fontWeight: "800", color: "#fff" },
    name: { fontSize: 18, lineHeight: 22, fontWeight: "800", color: c.ink },
    photoRole: { fontSize: 12, color: c.onDark.ink, marginTop: 4 },
    role: {
      fontSize: 12,
      fontWeight: "500",
      color: c.muted,
      marginTop: 4,
    },
    empId: {
      fontSize: 10.5,
      fontWeight: "600",
      color: c.accent,
      marginTop: 6,
    },

    body: { flex: 1, marginTop: -28 },
    content: { paddingHorizontal: 18, paddingBottom: 170 },

    statCard: {
      flexDirection: "row",
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      padding: 14,
      shadowColor: "#214F96",
      shadowOffset: { width: 0, height: 4 },
      shadowOpacity: 0.06,
      shadowRadius: 16,
      elevation: 3,
    },
    stat: { flex: 1, alignItems: "center" },
    statValue: { fontSize: 17, fontWeight: "800", color: c.ink },
    statLabel: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 4,
    },
    statDivider: { width: 1, backgroundColor: c.hair },

    sectionLabelRow: {
      flexDirection: "row",
      alignItems: "center",
      justifyContent: "space-between",
      marginTop: 20,
      marginBottom: 10,
      paddingHorizontal: 4,
    },
    sectionLabel: {
      fontSize: 11.5,
      fontWeight: "700",
      letterSpacing: 1.2,
      textTransform: "uppercase",
      color: c.muted,
    },
    menuCard: {
      backgroundColor: c.card,
      borderWidth: 1,
      borderColor: c.cardBorder,
      borderRadius: 22,
      marginTop: 12,
      overflow: "hidden",
    },
    menuRow: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      paddingHorizontal: 15,
      paddingVertical: 14,
    },
    menuDivider: { borderBottomWidth: 1, borderBottomColor: c.hair },
    menuTitle: { fontSize: 13, fontWeight: "600", color: c.ink },
    menuSub: {
      fontSize: 10.5,
      fontWeight: "500",
      color: c.muted,
      marginTop: 2,
    },

    logout: {
      marginTop: 12,
      paddingVertical: 14,
      borderRadius: 22,
      backgroundColor: c.bad.bg,
      alignItems: "center",
    },
    logoutText: { fontSize: 13, fontWeight: "700", color: c.bad.ink },
  });
