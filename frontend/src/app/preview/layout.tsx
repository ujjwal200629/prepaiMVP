import type { ReactNode } from "react";
import { PreviewShell } from "@/preview/components/PreviewShell";
import { PreviewStateProvider } from "@/preview/state/PreviewStateContext";
import "@/preview/styles/tokens.css";

export default function PreviewLayout({ children }: { children: ReactNode }) {
  return (
    <PreviewStateProvider>
      <PreviewShell>{children}</PreviewShell>
    </PreviewStateProvider>
  );
}
