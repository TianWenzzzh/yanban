export type DrawerProbe = {
  viewportHeight: number
  dialogScrollTop: number
  region: { top: number; bottom: number; left: number; right: number; width: number; height: number }
  dialog: { top: number; bottom: number; left: number; right: number; width: number; height: number; viewportWidth: number }
}

export declare function verifyDrawerProbe(probe: DrawerProbe, label: string): { visibleWidth: number; visibleHeight: number; scrollRequired: boolean }
