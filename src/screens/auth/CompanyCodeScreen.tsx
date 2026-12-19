import { useMemo, useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { Text, TextInput } from "@/components/Text";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { AuthShell } from "@/components/AuthShell";
import { useT } from "@/i18n";
import { describeError } from "@/services/api/http";
import { useTenant } from "@/services/tenant";

// Langkah pertama sebelum login: kode company menentukan server/site yang dihubungi.
// Dengan `isExpired`, layar yang sama memberi tahu langganan company sudah berakhir.
export function CompanyCodeScreen({
  isExpired = false,
}: {
  isExpired?: boolean;
}) {
  const { tenant, pilihCompany, gantiCompany, alasanKeluar } = useTenant();
  const [kode, setKode] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const t = useT();
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);

  const handleSubmit = async () => {
    if (!kode.trim()) return setError(t("kode.kosong"));
    setIsLoading(true);
    setError(null);
    try {
      await pilihCompany(kode);
    } catch (e) {
      setError(describeError(e));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthShell>
      <Text style={styles.headline}>
        {isExpired ? t("kode.berakhirJudul") : t("kode.judul")}
      </Text>
      <Text style={styles.subtext}>
        {isExpired
          ? t("kode.berakhirSub", { nama: tenant?.nama ?? "" })
          : t("kode.sub")}
      </Text>
      {isExpired ? (
        <Pressable onPress={gantiCompany}>
          <Text style={styles.link}>{t("kode.ganti")}</Text>
        </Pressable>
      ) : (
        <>
          <Text style={styles.fieldLabel}>{t("kode.label")}</Text>
          <View style={[styles.fieldBox, error ? styles.fieldError : null]}>
            <TextInput
              // Wider letter spacing only for a typed code: on the placeholder it pushed the text past the box.
              style={[styles.fieldInput, kode ? styles.fieldCode : null]}
              accessibilityLabel={t("kode.label")}
              value={kode}
              onChangeText={setKode}
              autoCapitalize="characters"
              autoCorrect={false}
              returnKeyType="go"
              onSubmitEditing={handleSubmit}
              placeholder={t("kode.isi")}
              placeholderTextColor={c.mutedLabel}
            />
          </View>
          {(error ?? alasanKeluar) && (
            <Text style={styles.errorText}>{error ?? alasanKeluar}</Text>
          )}
          <Pressable onPress={handleSubmit} disabled={isLoading}>
            <View style={styles.submitButton}>
              <Text style={styles.submitLabel}>
                {isLoading ? t("login.memproses") : t("kode.lanjut")}
              </Text>
            </View>
          </Pressable>
        </>
      )}
    </AuthShell>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    headline: {
      fontSize: 25,
      fontWeight: "800",
      color: c.ink,
      textAlign: "center",
    },
    subtext: {
      fontSize: 13.5,
      lineHeight: 20,
      color: c.muted,
      marginTop: 6,
      marginBottom: 20,
      textAlign: "center",
    },
    fieldLabel: {
      fontSize: 13,
      fontWeight: "600",
      color: c.ink,
      marginBottom: 8,
    },
    fieldBox: {
      borderWidth: 1,
      borderColor: c.fieldBorder,
      borderRadius: 12,
      minHeight: 52,
      justifyContent: "center",
      paddingHorizontal: 16,
    },
    fieldError: { borderColor: c.bad.ink },
    // No fixed line height and no zero padding box: Android clipped the glyphs.
    fieldInput: {
      fontSize: 16,
      color: c.ink,
      paddingVertical: 12,
      paddingHorizontal: 0,
    },
    fieldCode: { fontWeight: "600", letterSpacing: 1 },
    errorText: { color: c.bad.ink, fontSize: 13, marginTop: 10 },
    submitButton: {
      backgroundColor: c.accent,
      marginTop: 18,
      paddingVertical: 15,
      borderRadius: 12,
      alignItems: "center",
    },
    submitLabel: { color: "#fff", fontSize: 14.5, fontWeight: "700" },
    link: {
      fontSize: 14,
      fontWeight: "700",
      color: c.accent2,
      textAlign: "center",
      paddingVertical: 16,
    },
  });
