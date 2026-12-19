import Link from "next/link";

export default function NotFound() {
  return (
    <div className="p-10">
      <h1 className="text-xl font-semibold">Page not found</h1>
      <Link href="/tests" className="mt-3 inline-block text-indigo-600 hover:underline">
        Go to Tests
      </Link>
    </div>
  );
}
