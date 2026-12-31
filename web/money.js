// Model financial implications separately. Never convert a faster repeat or
// a hypothetical incident into savings. Positive and negative time are allowed.
function estimate({minutes, volume, rate, cost}) {
  if (![minutes,volume,rate,cost].every(Number.isFinite) || !Number.isSafeInteger(volume) ||
      volume < 0 || rate < 0 || cost < 0) return null;
  const hours = minutes * volume / 60;
  const capacity = hours * rate;
  const net = capacity - cost;
  const roi = cost > 0 ? 100 * net / cost : null;
  return [hours,capacity,net,roi ?? 0].every(Number.isFinite) ? {hours,capacity,net,roi} : null;
}
