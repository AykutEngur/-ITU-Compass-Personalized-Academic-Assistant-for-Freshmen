export function openLink(item) {
  if (item.item_type === "ANSWER" && Number.isInteger(item.data.conversation_id)) return "/assistant?c=" + item.data.conversation_id;
  if (item.item_type === "FACULTY_MATCH") {
    try {
      const url = new URL(item.data.official_url);
      if (url.protocol === "https:" && /(^|\.)itu\.edu\.tr$/.test(url.hostname)) return url.href;
    } catch { return null; }
  }
  if (["COURSE_PLAN", "SCENARIO"].includes(item.item_type)) return "/planner?saved=" + item.saved_item_id;
  return null;
}

export function pageLink(url, page) {
  return url.split("#")[0] + "#page=" + page;
}
