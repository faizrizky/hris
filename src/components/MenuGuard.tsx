import React from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { useNavigation } from "@react-navigation/native";
import { EmptyState } from "@/components/EmptyState";
import { Text } from "@/components/Text";
import { useT } from "@/i18n";
import type { AppNavigation } from "@/navigation/types";
import { useWebMenu } from "@/services/webMenu";
import { useTheme } from "@/theme/ThemeContext";

// Penjaga semua layar: jalan masuk apa pun (notifikasi, pintasan, menu yang baru dicabut) berhenti di sini
// bila layarnya tidak ada di menu web akun ini.
export function MenuGuard({
  route,
  children,
}: {
  route: { name: string; params?: object };
  children: React.ReactElement;
}) {
  const { canOpen } = useWebMenu();
  const navigation = useNavigation<AppNavigation>();
  const t = useT();
  const c = useTheme();
  const { kind } = (route.params ?? {}) as { kind?: string };
  if (canOpen(route.name, kind)) return children;
  return (
    <View style={[styles.wrap, { backgroundColor: c.bg }]}>
      <EmptyState title={t("menu.tutupJudul")} text={t("menu.tutupIsi")}>
        <Pressable
          accessibilityRole="button"
          style={[styles.btn, { backgroundColor: c.accent }]}
          onPress={() => navigation.navigate("Beranda", { screen: "HomeMain" })}
        >
          <Text style={styles.btnText}>{t("menu.keBeranda")}</Text>
        </Pressable>
      </EmptyState>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flex: 1, justifyContent: "center", paddingHorizontal: 18 },
  btn: {
    marginTop: 16,
    paddingHorizontal: 22,
    paddingVertical: 12,
    borderRadius: 14,
  },
  btnText: { fontSize: 13, fontWeight: "700", color: "#fff" },
});
