export function normalizeRoute(path) {
  return path.replace(/\/+$/, "").replace(/\/index\.html$/, "") || "/";
}

export async function loadSeoPage(path) {
  const slug = path.slice(1);
  if (!/^[a-z0-9-]+$/.test(slug)) return null;

  const url = `/data/seo/${slug}.json`;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const response = await fetch(url, {
        cache: attempt === 0 ? "no-cache" : "reload",
        signal: AbortSignal.timeout?.(4000),
      });
      if (response.status === 404) return null;
      if (!response.ok) continue;
      const page = await response.json();
      if (page?.slug === slug && typeof page.h1 === "string") return page;
    } catch {
      // The generated HTML stays visible if both requests fail.
    }
  }
  return null;
}
