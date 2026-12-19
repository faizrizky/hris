import { useMemo } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { Text, TextInput } from "@/components/Text";
import { Ionicons } from "@expo/vector-icons";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { useT } from "@/i18n";
import { AuthShell } from "@/components/AuthShell";
import { useLogin } from "@/hooks/useLogin";
import { useTenant } from "@/services/tenant";

export function LoginScreen() {
  const {
    email,
    setEmail,
    password,
    setPassword,
    isLoading,
    isRememberMe,
    setIsRememberMe,
    biometricName,
    isShowPassword,
    setIsShowPassword,
    error,
    signInWithBiometric,
    handleLogin,
  } = useLogin();
  const { tenant, gantiCompany } = useTenant();
  const t = useT();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  // Dikeluarkan dari luar (sesi berakhir / login di perangkat lain / dikeluarkan lewat Keamanan): beri tahu sekali.
  return (
    <AuthShell>
      <Text style={styles.sheetTitle}>{t("login.selamat")}</Text>
      <Text style={styles.sheetSubtitle}>
        {t("login.masukKe", { nama: tenant?.nama ?? "Sigi" })}
      </Text>

      <Text style={styles.fieldLabel}>{t("login.email")}</Text>
      <View style={styles.fieldBox}>
        <Ionicons name="person-outline" size={18} color={c.mutedLabel} />
        <TextInput
          style={styles.fieldInput}
          accessibilityLabel={t("login.email")}
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          autoCorrect={false}
          placeholder={t("login.usernameIsi")}
          placeholderTextColor={c.mutedLabel}
        />
      </View>

      <Text style={styles.fieldLabel}>{t("login.password")}</Text>
      <View style={styles.fieldBox}>
        <Ionicons name="lock-closed-outline" size={18} color={c.mutedLabel} />
        <TextInput
          style={styles.fieldInput}
          accessibilityLabel={t("login.password")}
          value={password}
          onChangeText={setPassword}
          secureTextEntry={!isShowPassword}
          placeholder={t("login.passwordIsi")}
          placeholderTextColor={c.mutedLabel}
        />
        <Pressable
          hitSlop={10}
          accessibilityRole="button"
          accessibilityLabel={
            isShowPassword ? t("login.sembunyikan") : t("login.lihat")
          }
          onPress={() => setIsShowPassword((v) => !v)}
        >
          <Ionicons
            name={isShowPassword ? "eye-off-outline" : "eye-outline"}
            size={19}
            color={c.muted}
          />
        </Pressable>
      </View>

      <View style={styles.rowBetween}>
        <Pressable
          style={styles.rememberRow}
          onPress={() => setIsRememberMe((v) => !v)}
        >
          <View style={[styles.checkbox, isRememberMe && styles.checkboxOn]}>
            {isRememberMe && (
              <Ionicons name="checkmark" size={11} color="#fff" />
            )}
          </View>
          <Text style={styles.rememberLabel}>{t("login.ingat")}</Text>
        </Pressable>
        <Text style={styles.forgotLabel}>{t("login.lupa")}</Text>
      </View>

      <Text style={styles.hint}>
        {error && <Text style={styles.errorText}>{error}</Text>}
      </Text>

      <Pressable onPress={handleLogin} disabled={isLoading}>
        <View style={styles.submitButton}>
          <Text style={styles.submitLabel}>
            {isLoading ? t("login.memproses") : t("login.masuk")}
          </Text>
          <Ionicons name="arrow-forward" size={17} color="#fff" />
        </View>
      </Pressable>

      <View style={styles.dividerRow}>
        <View style={styles.dividerLine} />
        <Text style={styles.dividerLabel}>{t("login.atau")}</Text>
        <View style={styles.dividerLine} />
      </View>

      <Pressable
        style={styles.faceIdButton}
        onPress={signInWithBiometric}
        disabled={isLoading}
      >
        <View style={styles.faceIdIcon}>
          <View style={styles.faceIdIconInner} />
        </View>
        <Text style={styles.faceIdLabel}>
          {t("login.faceId", { nama: biometricName })}
        </Text>
      </Pressable>

      <Pressable onPress={gantiCompany} disabled={isLoading}>
        <Text style={styles.serverToggle}>
          {tenant?.nama ?? "—"}
          {"  ·  "}
          <Text style={styles.serverLink}>{t("kode.ganti")}</Text>
        </Text>
      </Pressable>
    </AuthShell>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    sheetTitle: {
      fontSize: 25,
      fontWeight: "800",
      color: c.ink,
      textAlign: "center",
    },
    sheetSubtitle: {
      fontSize: 13.5,
      color: c.muted,
      marginTop: 6,
      marginBottom: 18,
      textAlign: "center",
    },
    fieldLabel: {
      fontSize: 13,
      fontWeight: "600",
      color: c.ink,
      marginBottom: 6,
    },
    fieldBox: {
      flexDirection: "row",
      alignItems: "center",
      gap: 10,
      borderWidth: 1,
      borderColor: c.fieldBorder,
      borderRadius: 12,
      paddingHorizontal: 13,
      marginBottom: 12,
    },
    fieldInput: {
      flex: 1,
      fontSize: 14,
      color: c.ink,
      paddingVertical: 12,
      paddingHorizontal: 0,
    },

    rowBetween: {
      flexDirection: "row",
      justifyContent: "space-between",
      alignItems: "center",
      marginTop: 14,
    },
    rememberRow: { flexDirection: "row", alignItems: "center", gap: 8 },
    checkbox: {
      width: 17,
      height: 17,
      borderRadius: 5,
      borderWidth: 1.5,
      borderColor: c.accent,
      alignItems: "center",
      justifyContent: "center",
    },
    checkboxOn: { backgroundColor: c.accent },
    rememberLabel: { fontSize: 12, color: c.muted, fontWeight: "500" },
    forgotLabel: { fontSize: 12, fontWeight: "600", color: c.accent2 },

    hint: { fontSize: 11, color: c.muted, marginTop: 10, lineHeight: 15 },

    submitButton: {
      marginTop: 6,
      paddingVertical: 15,
      borderRadius: 12,
      backgroundColor: c.accent,
      flexDirection: "row",
      gap: 8,
      alignItems: "center",
      justifyContent: "center",
    },
    submitLabel: { color: "#fff", fontSize: 15, fontWeight: "700" },

    dividerRow: {
      flexDirection: "row",
      alignItems: "center",
      gap: 12,
      marginTop: 16,
      marginBottom: 14,
    },
    dividerLine: { flex: 1, height: 1, backgroundColor: c.hair },
    dividerLabel: { fontSize: 11, color: c.mutedLabel, fontWeight: "500" },

    faceIdButton: {
      flexDirection: "row",
      alignItems: "center",
      justifyContent: "center",
      gap: 9,
      borderWidth: 1,
      borderColor: c.fieldBorder,
      borderRadius: 12,
      paddingVertical: 13,
    },
    faceIdIcon: {
      width: 18,
      height: 18,
      borderWidth: 2,
      borderColor: c.accent,
      borderRadius: 6,
      alignItems: "center",
      justifyContent: "center",
    },
    faceIdIconInner: {
      position: "absolute",
      top: 3,
      left: 3,
      right: 3,
      bottom: 3,
      borderRadius: 2,
      backgroundColor: c.info.bg,
    },
    faceIdLabel: { fontSize: 13.5, fontWeight: "600", color: c.ink },
    serverToggle: {
      fontSize: 12,
      color: c.muted,
      marginTop: 16,
      textAlign: "center",
    },
    serverLink: { fontWeight: "700", color: c.accent },
    errorText: { color: c.bad.ink, fontSize: 13, marginBottom: 10 },
  });
