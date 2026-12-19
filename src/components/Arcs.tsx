import React from "react";
import { View } from "react-native";
import { useTheme } from "@/theme/ThemeContext";

// Lengkungan biru di pojok kanan atas, sama dengan latar halaman login web.
export function Arcs() {
  const c = useTheme();
  return (
    <View
      pointerEvents="none"
      style={{ position: "absolute", top: 0, right: 0 }}
    >
      <View
        style={{
          position: "absolute",
          width: 420,
          height: 420,
          borderRadius: 210,
          right: -190,
          top: -270,
          backgroundColor: c.arc,
        }}
      />
      <View
        style={{
          position: "absolute",
          width: 520,
          height: 520,
          borderRadius: 260,
          right: -330,
          top: -250,
          borderWidth: 26,
          borderColor: c.arc,
        }}
      />
    </View>
  );
}
