import React, { useState } from "react";
import { RefreshControl } from "react-native";
import { waitUntilIdle } from "@/services/api/http";
import { useTheme } from "@/theme/ThemeContext";

// Tarik ke bawah untuk memuat ulang. Berikan elemennya ke prop `refreshControl` pada ScrollView/FlatList.
export function usePullRefresh(...reloads: (() => void)[]) {
  const c = useTheme();
  const [isRefreshing, setIsRefreshing] = useState(false);
  const refresh = () => {
    setIsRefreshing(true);
    reloads.forEach((reload) => reload());
    void waitUntilIdle().then(() => setIsRefreshing(false));
  };
  return (
    <RefreshControl
      refreshing={isRefreshing}
      onRefresh={refresh}
      colors={[c.accent]}
      tintColor={c.accent}
    />
  );
}
