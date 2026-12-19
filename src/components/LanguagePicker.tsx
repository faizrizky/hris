import React from "react";
import { Pressable, View } from "react-native";
import { Text } from "@/components/Text";
import { useTheme } from "@/theme/ThemeContext";
import { useLanguage } from "@/i18n";
import { hrisApi } from "@/services/api";

// Dua tombol kecil untuk memilih bahasa aplikasi (ID / EN).
export function LanguagePicker() {
  const c = useTheme();
  const { language, setLanguage } = useLanguage();
  return (
    <View style={{ flexDirection: "row", gap: 6 }}>
      {(["id", "en"] as const).map((b) => {
        const isActive = language === b;
        return (
          <Pressable
            key={b}
            onPress={() => {
              setLanguage(b);
              // Disimpan ke akun ERPNext; sebelum login atau gagal, cukup lokal.
              hrisApi.setLanguage(b).catch(() => {});
            }}
            style={{
              paddingHorizontal: 12,
              paddingVertical: 7,
              borderRadius: 999,
              backgroundColor: isActive ? c.accent : c.chip,
            }}
          >
            <Text
              style={{
                fontSize: 11.5,
                fontWeight: "700",
                color: isActive ? "#fff" : c.muted,
              }}
            >
              {b.toUpperCase()}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}
