import { describe, expect, it } from 'vitest'
import { verifyDrawerProbe } from '../dev/capture-geometry.mjs'

function fixture() {
  return {
    expectedRegion: '.drawer__abstract',
    region: { top: 100, bottom: 300, left: 20, right: 300, width: 280, height: 200 },
    viewportHeight: 800,
    windowInnerWidth: 320,
    dialogScrollTop: 0,
    dialog: {
      top: 0, bottom: 800, left: 0, right: 320, width: 320, height: 800,
      viewportWidth: 320, viewportHeight: 800, bottomGap: 0,
    },
  }
}

describe('drawer capture geometry', () => {
  it('accepts a fully visible region at the expected scroll position', () => {
    expect(verifyDrawerProbe(fixture(), 'evidence')).toMatchObject({ visibleWidth: 280, visibleHeight: 200, scrollRequired: false })
  })

  it('measures the 380px layout viewport independently of a 390px window with classic scrollbars', () => {
    const probe = fixture()
    probe.windowInnerWidth = 390
    probe.dialog = {
      top: 0, bottom: 800, left: 0, right: 380, width: 380, height: 800,
      viewportWidth: 380, viewportHeight: 800, bottomGap: 0,
    }
    expect(verifyDrawerProbe(probe, 'mobile-drawer')).toMatchObject({ visibleWidth: 280, visibleHeight: 200 })
  })

  it('rejects a one-pixel sliver instead of any intersection', () => {
    const probe = fixture()
    probe.region.top = -10
    probe.region.bottom = 1
    probe.region.height = 11
    expect(() => verifyDrawerProbe(probe, 'evidence')).toThrow(/visible|intersection/i)
  })

  it('requires scrolling when the region cannot be fully visible at scroll top', () => {
    const probe = fixture()
    probe.region.top = 750
    probe.region.bottom = 850
    probe.region.height = 100
    expect(() => verifyDrawerProbe(probe, 'drawer-audit')).toThrow(/scroll/i)
  })

  it('accepts the scroll offset that brings a lower region into view', () => {
    const probe = fixture()
    probe.region.top = 650
    probe.region.bottom = 750
    probe.region.height = 100
    probe.dialogScrollTop = 100
    expect(verifyDrawerProbe(probe, 'drawer-audit')).toMatchObject({ visibleHeight: 100, scrollRequired: true })
  })

  it('rejects a nonzero scroll offset when the region is already visible at scroll top', () => {
    const probe = fixture()
    probe.dialogScrollTop = 40
    expect(() => verifyDrawerProbe(probe, 'evidence')).toThrow(/scroll/i)
  })

  it('rejects a dialog outside the viewport', () => {
    const probe = fixture()
    probe.dialog.bottom = 820
    probe.dialog.bottomGap = -20
    expect(() => verifyDrawerProbe(probe, 'mobile-drawer')).toThrow(/dialog|viewport/i)
  })
})
