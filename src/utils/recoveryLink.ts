/** Whether an address is one of the password reset links Supabase emails out. */
export function isRecoveryLink(address: string): boolean {
  const { searchParams, hash } = new URL(address);
  // Newer links carry a code; older ones a token in the hash. Some setups name the type in either.
  return (
    Boolean(searchParams.get("code")) ||
    searchParams.get("type") === "recovery" ||
    hash.includes("access_token=") ||
    hash.includes("type=recovery")
  );
}
