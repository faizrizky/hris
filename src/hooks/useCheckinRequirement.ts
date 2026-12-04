import { useCallback, useRef } from "react";
import { useFocusEffect } from "@react-navigation/native";
import { useConfirm } from "@/components/ConfirmDialog";
import { useT } from "@/i18n";
import type { AppNavigation } from "@/navigation/types";
import { hrisApi } from "@/services/api";
import { useSession } from "@/services/session";

// Syarat Clock In yang belum lengkap: tampilkan modal berisi langkah berikutnya dan antar ke halamannya.
export function useCheckinRequirement(
  navigation: AppNavigation,
  isMissing: boolean,
) {
  const t = useT();
  const confirm = useConfirm();
  const { employee } = useSession();
  const isOpen = useRef(false);

  const showRequirement = useCallback(async () => {
    if (!employee || isOpen.current) return;
    isOpen.current = true;
    try {
      // Dibaca ulang: pengguna bisa baru saja melengkapi salah satu syarat.
      const face = await hrisApi.getFaceStatus();
      let need: "menunggu" | "tinjau" | "identitas" | "foto" | "wajah";
      if (face.state === "active" || face.state === "needs_reenroll") return;
      if (face.state === "pending") need = "menunggu";
      else if (!face.ktpUrl) {
        const docs = await hrisApi.getDocuments(employee.id);
        const isWaiting = docs.some(
          (d) => d.category === "identitas" && d.status === "pending",
        );
        need = isWaiting ? "tinjau" : "identitas";
      } else need = face.profileUrl ? "wajah" : "foto";

      const target = {
        menunggu: null,
        tinjau: { screen: "ProfileDocs" },
        identitas: {
          screen: "ProfileUpload",
          params: { category: "identitas" },
        },
        foto: { screen: "ProfilePhoto" },
        wajah: { screen: "FaceEnroll" },
      }[need];
      const isAccepted = await confirm({
        title: t(`syarat.${need}.judul`),
        message: t(`syarat.${need}.pesan`),
        tone: "warn",
        confirmText: t(`syarat.${need}.tombol`),
        cancelText: target ? t("fe.nanti") : null,
      });
      if (isAccepted && target) {
        navigation.navigate("Profil", { ...target, initial: false });
      }
    } catch {
      // gagal jaringan: tombol bisa ditekan lagi
    } finally {
      isOpen.current = false;
    }
  }, [employee, confirm, t, navigation]);

  useFocusEffect(
    useCallback(() => {
      if (isMissing) void showRequirement();
    }, [isMissing, showRequirement]),
  );

  return showRequirement;
}
