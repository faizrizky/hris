import React, { useMemo, useRef, useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { Text } from "@/components/Text";
import { Palette } from "@/theme/colors";
import { useTheme } from "@/theme/ThemeContext";
import { useConfirm } from "./ConfirmDialog";
import { useT } from "@/i18n";
import { describeError } from "@/services/api/http";
import { openAttachment } from "@/utils/attachment";

// PDF slip gaji dari template cetak ERPNext site company (lihat server script hris_print_pdf).
export function PdfButton({ slipId }: { slipId?: string }) {
  const c = useTheme();
  const styles = useMemo(() => makeStyles(c), [c]);
  const confirm = useConfirm();
  const t = useT();
  const pdfRef = useRef<View>(null);
  const [isDownloading, setIsDownloading] = useState(false);

  const download = async () => {
    if (!slipId || isDownloading) return;
    setIsDownloading(true);
    let message: string | null = null;
    try {
      const path = `/api/method/hris_print_pdf?doctype=Salary%20Slip&name=${encodeURIComponent(slipId)}`;
      if (!(await openAttachment(path, `${slipId}.pdf`)))
        message = t("cmp.pdfPesan");
    } catch (e) {
      message = describeError(e);
    } finally {
      setIsDownloading(false);
    }
    if (message)
      void confirm({
        title: t("cmp.pdfJudul"),
        message,
        tone: "bad",
        confirmText: t("umum.mengerti"),
        cancelText: null,
        from: pdfRef,
        fromColor: c.info.bg,
        fromTextColor: c.info.ink,
        fromLabel: t("cmp.unduhPdf"),
      });
  };

  return (
    <Pressable
      ref={pdfRef}
      accessibilityRole="button"
      disabled={!slipId || isDownloading}
      style={[styles.btn, !slipId && { opacity: 0.5 }]}
      onPress={() => void download()}
    >
      <Text style={styles.text}>
        {isDownloading ? t("cmp.mengunduh") : t("cmp.unduhPdf")}
      </Text>
    </Pressable>
  );
}

const makeStyles = (c: Palette) =>
  StyleSheet.create({
    btn: {
      paddingHorizontal: 13,
      paddingVertical: 8,
      borderRadius: 999,
      backgroundColor: c.info.bg,
    },
    text: { fontSize: 11.5, fontWeight: "600", color: c.info.ink },
  });
