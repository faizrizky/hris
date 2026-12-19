import React, { createContext, forwardRef, useContext } from "react";
import {
  StyleProp,
  StyleSheet,
  Text as RNText,
  TextInput as RNTextInput,
  TextInputProps,
  TextProps,
  TextStyle,
} from "react-native";

const InsideText = createContext(false);

// Teks di dalam teks tanpa fontWeight tidak diberi font, supaya ikut ketebalan induknya.
function inter(style: StyleProp<TextStyle>, isNested: boolean) {
  const weight = StyleSheet.flatten(style)?.fontWeight;
  if (weight === undefined && isNested) return style;
  const n = weight === "bold" ? 700 : Number(weight) || 400;
  const file = Math.min(800, Math.max(400, n));
  return [
    style,
    { fontFamily: `Inter-${file}`, fontWeight: "normal" as const },
  ];
}

export const Text = forwardRef<RNText, TextProps>(function Text(
  { style, ...props },
  ref,
) {
  const isNested = useContext(InsideText);
  return (
    <InsideText.Provider value>
      <RNText ref={ref} {...props} style={inter(style, isNested)} />
    </InsideText.Provider>
  );
});

export const TextInput = forwardRef<RNTextInput, TextInputProps>(
  function TextInput({ style, ...props }, ref) {
    return <RNTextInput ref={ref} {...props} style={inter(style, false)} />;
  },
);
