import React from "react";
import {
  Image,
  KeyboardAvoidingView,
  ScrollView,
  StyleSheet,
  View,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useTheme, useThemeMode } from "@/theme/ThemeContext";
import { Arcs } from "./Arcs";
import { LanguagePicker } from "./LanguagePicker";

const BUILDING_H = 230;

// Kerangka layar sebelum masuk (kode company dan login): logo, kartu form, gedung di dasar layar.
export function AuthShell({ children }: { children: React.ReactNode }) {
  const c = useTheme();
  const insets = useSafeAreaInsets();
  const isDark = useThemeMode().mode === "dark";
  return (
    <KeyboardAvoidingView
      behavior="padding"
      style={{ flex: 1, backgroundColor: c.bg }}
    >
      <View style={styles.building} pointerEvents="none">
        <Image
          source={require("../../assets/building.jpg")}
          resizeMode="cover"
          style={{ width: "100%", height: "100%", opacity: isDark ? 0.25 : 1 }}
        />
        <LinearGradient
          colors={[c.bg, "transparent"]}
          locations={[0, 0.5]}
          style={StyleSheet.absoluteFill}
        />
      </View>
      <Arcs />
      <ScrollView
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{
          flexGrow: 1,
          paddingTop: insets.top + 12,
          paddingHorizontal: 20,
          paddingBottom: insets.bottom + 16,
        }}
      >
        <View style={styles.top}>
          <Image
            source={
              isDark
                ? require("../../assets/sigi-logo-white.png")
                : require("../../assets/sigi-logo.png")
            }
            resizeMode="contain"
            style={styles.logo}
          />
          <LanguagePicker />
        </View>
        <View style={styles.center}>
          <View style={[styles.card, { backgroundColor: c.card }]}>
            {children}
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  building: {
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    height: BUILDING_H,
  },
  top: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  logo: { width: 96, height: 40 },
  center: { flexGrow: 1, justifyContent: "center", paddingVertical: 24 },
  card: {
    borderRadius: 24,
    paddingHorizontal: 22,
    paddingVertical: 24,
    shadowColor: "#214F96",
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.12,
    shadowRadius: 24,
    elevation: 5,
  },
});
