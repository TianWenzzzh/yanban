export function acceptanceGate(acceptance) {
  const current = acceptance && (
    Object.hasOwn(acceptance, 'pass')
    || Object.hasOwn(acceptance, 'checks')
    || Object.hasOwn(acceptance, 'consoleErrors')
    || Object.hasOwn(acceptance, 'failedRequests')
  )
  if (current) {
    const passed = acceptance.pass === true
      && Array.isArray(acceptance.checks)
      && acceptance.checks.length > 0
      && acceptance.checks.every(check => check?.pass === true)
      && Array.isArray(acceptance.consoleErrors)
      && acceptance.consoleErrors.length === 0
      && Array.isArray(acceptance.failedRequests)
      && acceptance.failedRequests.length === 0
    return { passed, status: passed ? 'PASS' : 'FAIL', schema: 'current' }
  }
  const passed = acceptance?.status === 'PASS'
  return { passed, status: passed ? 'PASS' : acceptance?.status ?? 'MISSING', schema: 'legacy' }
}

/**
 * Reviewer F1/F4: `verify` rc=0 only means the chain said stop-or-pass. The freeze credential also needs
 * the run to prove (a) no instrument switch was set, (b) no published frame was shot while the instrument
 * could not see motion, and (c) every byte-identical frame pair is declared. An absent block is treated
 * as unknown, not as clean.
 */
export function instrumentGate(verify) {
  const instrument = verify?.e2e?.instrument
  if (!instrument || typeof instrument !== 'object') {
    return { passed: false, status: 'MISSING', reason: 'verify manifest has no e2e.instrument block' }
  }
  const inertFrames = Array.isArray(instrument.inertFrames) ? instrument.inertFrames : []
  const undeclared = Array.isArray(instrument.frameAudit?.undeclared) ? instrument.frameAudit.undeclared : null
  if (undeclared === null) return { passed: false, status: 'FAIL', reason: 'instrument.frameAudit.undeclared is absent' }
  const passed = instrument.bypassed !== true && inertFrames.length === 0 && undeclared.length === 0
  return {
    passed,
    status: passed ? 'PASS' : 'FAIL',
    bypassed: instrument.bypassed === true,
    inertFrames: inertFrames.length,
    undeclaredDuplicates: undeclared.length,
  }
}

export function freezeGatePasses({ budget, verify, acceptance, publication, visualGate }) {
  const verifyPassed = verify?.overallRc === 0
    && Array.isArray(verify.steps)
    && verify.steps.length > 0
    && verify.steps.every(step => step.rc === 0)
  const counts = visualGate?.counts
  const visualApproved = visualGate?.humanVerdict === 'approved'
    && Number.isInteger(visualGate.total)
    && visualGate.total > 0
    && Boolean(counts)
    && ['pass', 'issue', 'skip', 'pending'].every(key => Number.isInteger(counts[key]) && counts[key] >= 0)
    && counts.pass === visualGate.total
    && counts.issue === 0
    && counts.skip === 0
    && counts.pending === 0
  return budget?.gateOk === true
    && verifyPassed
    && instrumentGate(verify).passed
    && acceptanceGate(acceptance).passed
    && publication?.status === 'PASS'
    && visualApproved
}
