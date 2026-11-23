/** Shape skeleton bar (shadcn/vercel pattern): one pulsing div, zero dependencies. */
export default function Skeleton({ className = '' }: { className?: string }) {
  return <div aria-hidden="true" className={`skeleton ${className}`.trim()} />
}