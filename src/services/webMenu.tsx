// Menu web akun yang login, dipakai untuk menentukan menu dan layar yang tampil di aplikasi.

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { AppState } from "react-native";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { makeCanOpen, type CanOpen } from "@/navigation/webMenu";
import { hrisApi } from "@/services/api";
import { useSession } from "@/services/session";
import { useTenant } from "@/services/tenant";

const MENU_KEY = "hris.menuWeb";

interface StoredMenu {
  owner: string; // company + karyawan: menu akun lain tidak boleh terpakai
  links: string[];
}

const WebMenuContext = createContext<{
  canOpen: CanOpen;
  refreshMenu: () => void;
}>({ canOpen: makeCanOpen(null), refreshMenu: () => {} });

export function WebMenuProvider({ children }: { children: React.ReactNode }) {
  const { employee } = useSession();
  const { tenant } = useTenant();
  const owner = employee ? `${tenant?.kode ?? ""}/${employee.id}` : null;
  const [menu, setMenu] = useState<StoredMenu | null>(null);

  const refreshMenu = useCallback(() => {
    if (!owner) return;
    hrisApi
      .getWebMenu()
      .then((links) => {
        const next = { owner, links };
        setMenu(next);
        AsyncStorage.setItem(MENU_KEY, JSON.stringify(next)).catch(() => {});
      })
      .catch(() => {}); // gagal: tetap memakai menu terakhir
  }, [owner]);

  useEffect(() => {
    if (!owner) return;
    AsyncStorage.getItem(MENU_KEY)
      .then((v) => {
        const stored = v ? (JSON.parse(v) as StoredMenu) : null;
        // Jawaban server yang sudah lebih dulu datang tidak ditimpa simpanan lama.
        if (stored?.owner === owner)
          setMenu((now) => (now?.owner === owner ? now : stored));
      })
      .catch(() => {});
    refreshMenu();
    const sub = AppState.addEventListener("change", (s) => {
      if (s === "active") refreshMenu();
    });
    return () => sub.remove();
  }, [owner, refreshMenu]);

  const links = menu && menu.owner === owner ? menu.links : null;
  const value = useMemo(
    () => ({ canOpen: makeCanOpen(links), refreshMenu }),
    [links, refreshMenu],
  );
  return (
    <WebMenuContext.Provider value={value}>{children}</WebMenuContext.Provider>
  );
}

export const useWebMenu = () => useContext(WebMenuContext);
