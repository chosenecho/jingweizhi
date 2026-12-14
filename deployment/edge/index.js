export default {
 async fetch(request) {
  const url = new URL(request.url);
  if (url.protocol !== "https:") { url.protocol = "https:"; return Response.redirect(url.href, 308); }
  if (!["GET", "HEAD"].includes(request.method)) return new Response("Method not allowed", {status:405,headers:{Allow:"GET, HEAD"}});
  // Keep the origin fixed. User input can only select a path and query.
  const origin = new URL(url.pathname + url.search, "https://jingweizhi.pages.dev");
  if (origin.hostname !== "jingweizhi.pages.dev") return new Response("Bad path",{status:400});
  const headers=new Headers(request.headers);
  for (const h of ["cookie","authorization","host"]) headers.delete(h);
  const response = await fetch(origin.href, {method:request.method,headers,redirect:"manual"});
  const result = new Response(response.body, response);
  const location=result.headers.get("Location");
  if(location){const dest=new URL(location,origin);if(dest.hostname===origin.hostname){dest.hostname=url.hostname;result.headers.set("Location",dest.href);}}
  result.headers.set("X-Content-Type-Options", "nosniff");
  result.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  result.headers.set("X-Jingweizhi-Origin", "pages");
  return result;
 }
};
