// Copy-email button in the contact section; falls back to selecting the address.
(function () {
  var button = document.getElementById("copy-email");
  if (!button) return;
  var label = button.textContent;
  button.addEventListener("click", function () {
    var email = button.getAttribute("data-email");
    var done = function () {
      button.textContent = button.getAttribute("data-done");
      setTimeout(function () { button.textContent = label; }, 2000);
    };
    var select = function () {
      var link = button.parentNode.querySelector("a");
      var range = document.createRange();
      range.selectNodeContents(link);
      var selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(email).then(done, select);
    } else {
      select();
    }
  });
})();

// Light / dark toggle. The page starts in the system theme; a click stores the visitor's choice.
(function () {
  var button = document.getElementById("theme-toggle");
  if (!button) return;
  var root = document.documentElement;
  var systemDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)");
  button.addEventListener("click", function () {
    var current = root.getAttribute("data-theme") || (systemDark && systemDark.matches ? "dark" : "light");
    var next = current === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("ukg-theme", next); } catch (e) {}
  });
})();

// Contact form: posts to /api/contact (tools/server/contact_server.py) and shows the result under the button.
(function () {
  var form = document.getElementById("contact-form");
  if (!form || !window.fetch) return;
  var status = form.querySelector(".form-status");
  var button = form.querySelector("button[type=submit]");
  var say = function (key, isError) {
    status.textContent = form.getAttribute("data-" + key);
    status.className = "form-status" + (isError ? " is-error" : " is-ok");
  };
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var data = {};
    Array.prototype.forEach.call(form.elements, function (field) { if (field.name) data[field.name] = field.value; });
    if (!data.name.trim() || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(data.email.trim()) || data.message.trim().length < 5) {
      say("invalid", true);
      return;
    }
    button.disabled = true;
    say("sending", false);
    fetch(form.action, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) })
      .then(function (response) {
        if (response.ok) { form.reset(); say("sent", false); }
        else if (response.status === 429) { say("limited", true); }
        else if (response.status === 400) { say("invalid", true); }
        else { say("error", true); }
      })
      .catch(function () { say("error", true); })
      .then(function () { button.disabled = false; });
  });
})();

// Live ticker under the header: game facts, plus Bumper Brawl numbers from /api/stats (tools/server/stats_server.py)
// once there are any, refreshed every 30 seconds while the tab is visible. Without the stats it shows the facts alone.
(function () {
  var section = document.getElementById("live");
  if (!section) return;
  var texts = JSON.parse(section.getAttribute("data-texts"));
  var facts = texts.info || [];
  var track = section.querySelector(".live-items");
  var lang = document.documentElement.lang || "en";
  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var shownKey = "";
  var pending = null;

  var num = function (n) { return Number(n).toLocaleString(lang); };
  var fill = function (key, values) {
    return texts[key].replace(/\{(\w+)\}/g, function (_, name) { return values[name]; });
  };
  var ago = function (seconds) {
    if (seconds < 60) return texts.now;
    if (seconds < 3600) return fill("min", { n: Math.floor(seconds / 60) });
    return fill("hour", { n: Math.floor(seconds / 3600) });
  };

  var items = function (stats) {
    var list = [];
    var today = stats.today, total = stats.total;
    if (stats.online > 0) {
      list.push(stats.online === 1 ? texts.online_one : fill("online", { n: num(stats.online) }));
      if (stats.in_match > 0) list.push(fill("in_match", { n: num(stats.in_match) }));
    }
    (stats.recent || []).slice(0, 3).forEach(function (r) {
      var when = " · " + ago(stats.now - r.t);
      if (r.e === "match_end" && r.m) {
        // Matches only bots played (or one player with bots) read better without "0 players" / "1 players".
        var key = r.n > 1 ? "recent_match" : r.n === 1 ? "recent_match_one" : "recent_match_bots";
        list.push(fill(key, { map: r.m, mode: r.g, n: num(r.n) }) + when);
      }
      else if (r.e === "room_created") list.push(texts.recent_room + when);
    });
    if (today.matches > 0) list.push(fill("today_matches", { n: num(today.matches) }));
    if (today.rooms > 0) list.push(fill("today_rooms", { n: num(today.rooms) }));
    if (today.sessions > 0) list.push(fill("today_sessions", { n: num(today.sessions) }));
    if (today.top_map) list.push(fill("top_map", { map: today.top_map }));
    if (total.matches > 0) list.push(fill("total_matches", { n: num(total.matches) }));
    if (total.player_minutes >= 60) list.push(fill("total_hours", { n: num(Math.floor(total.player_minutes / 60)) }));
    if (total.peak_online > 1) list.push(fill("peak", { n: num(total.peak_online) }));
    var net = stats.net;
    if (net) {
      var mbps = net.mbps_in + net.mbps_out;
      if (mbps >= 0.01) list.push(fill("net_rate", { n: mbps.toLocaleString(lang, { maximumFractionDigits: 2 }) }));
      if (net.month_gb >= 1) list.push(fill("net_month", { n: num(Math.round(net.month_gb)) }));
    }
    return list;
  };

  var render = function (list) {
    track.textContent = "";
    // Two copies side by side, so the strip loops without a gap (the second is hidden from screen readers).
    for (var copy = 0; copy < (reducedMotion ? 1 : 2); copy++) {
      var group = document.createElement("span");
      group.className = "live-group";
      if (copy > 0) group.setAttribute("aria-hidden", "true");
      list.forEach(function (text) {
        var item = document.createElement("span");
        item.className = "live-item";
        item.textContent = text;
        group.appendChild(item);
      });
      track.appendChild(group);
    }
    // About 70 pixels a second, whatever the text length.
    track.style.animationDuration = Math.max(20, track.scrollWidth / 2 / 70) + "s";
  };

  // A new text waits until the strip has gone round once, so it doesn't jump mid-sentence.
  track.addEventListener("animationiteration", function () {
    if (pending) { render(pending); pending = null; }
  });

  var load = function () {
    if (document.hidden || !window.fetch) return;
    fetch("/api/stats", { cache: "no-store" })
      .then(function (response) { return response.ok ? response.json() : null; })
      .catch(function () { return null; })
      .then(function (stats) {
        var list = (stats ? items(stats) : []).concat(facts);
        var key = list.join("|");
        if (key === shownKey || !list.length) return;
        section.hidden = false;
        // The first text goes up at once; later changes wait for the strip to come round.
        if (!shownKey || reducedMotion) { render(list); pending = null; }
        else pending = list;
        shownKey = key;
      });
  };
  load();
  setInterval(load, 30000);
  document.addEventListener("visibilitychange", load);
})();

// Google Analytics only with consent (KVKK cookie guidance): the head script loads it when "granted" is stored, the
// bar asks once, and "Cookie settings" in the footer asks again. Turning it off removes its cookies and reloads, so
// the already-running tag stops too.
(function () {
  var bar = document.getElementById("consent");
  if (!bar) return;
  var read = function () { try { return localStorage.getItem("ukg-consent"); } catch (e) { return null; } };
  var removeAnalyticsCookies = function () {
    document.cookie.split(";").forEach(function (cookie) {
      var name = cookie.split("=")[0].trim();
      if (name !== "_ga" && name.indexOf("_ga_") !== 0) return;
      [location.hostname, "." + location.hostname.replace(/^www\./, "")].forEach(function (domain) {
        document.cookie = name + "=; Max-Age=0; path=/; domain=" + domain;
      });
      document.cookie = name + "=; Max-Age=0; path=/";
    });
  };
  bar.addEventListener("click", function (event) {
    var choice = event.target.getAttribute("data-choice");
    if (!choice) return;
    var previous = read();
    try { localStorage.setItem("ukg-consent", choice); } catch (e) {}
    bar.hidden = true;
    if (choice === "granted") {
      if (window.ukgAnalytics) window.ukgAnalytics();
    } else {
      removeAnalyticsCookies();
      if (previous === "granted") location.reload();
    }
  });
  var open = document.getElementById("consent-open");
  if (open) open.addEventListener("click", function () { bar.hidden = false; });
  if (read() !== "granted" && read() !== "denied") bar.hidden = false;
})();

// Trailers: the thumbnail turns into the YouTube player (no-cookie domain) while the mouse rests on it, muted, and
// stops when the mouse leaves. A click or tap starts it with sound and controls, and then it stays.
(function () {
  var trailers = document.querySelectorAll(".trailer[data-yt]");
  if (!trailers.length) return;
  var canHover = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var play = function (box, withSound) {
    var id = box.getAttribute("data-yt");
    var old = box.querySelector("iframe");
    if (old) old.remove();
    var frame = document.createElement("iframe");
    frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&playsinline=1&rel=0&modestbranding=1" +
      (withSound ? "&mute=0" : "&mute=1&controls=0&loop=1&playlist=" + id);
    frame.title = box.getAttribute("data-title");
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    box.appendChild(frame);
    box.classList.add("is-playing");
  };
  var stop = function (box) {
    var frame = box.querySelector("iframe");
    if (frame) frame.remove();
    box.classList.remove("is-playing");
  };
  Array.prototype.forEach.call(trailers, function (box) {
    var timer = 0;
    if (canHover) {
      box.addEventListener("mouseenter", function () {
        if (box.classList.contains("is-pinned")) return;
        timer = setTimeout(function () { play(box, false); }, 250);  // not for a mouse that only passes over
      });
      box.addEventListener("mouseleave", function () {
        clearTimeout(timer);
        if (!box.classList.contains("is-pinned")) stop(box);
      });
    }
    box.querySelector(".trailer-start").addEventListener("click", function () {
      clearTimeout(timer);
      box.classList.add("is-pinned");
      play(box, true);
    });
  });
})();

// Tell a friend: on phones the system share sheet comes first; everywhere a button copies the link.
(function () {
  var blocks = document.querySelectorAll(".share");
  if (!blocks.length) return;
  var touch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;
  Array.prototype.forEach.call(blocks, function (block) {
    var url = block.getAttribute("data-url");
    var native = block.querySelector(".share-native");
    if (navigator.share && touch) {
      native.hidden = false;
      block.classList.add("is-native");
      native.addEventListener("click", function () {
        navigator.share({ title: block.getAttribute("data-title"), text: block.getAttribute("data-text"), url: url })
          .catch(function () {});
      });
    }
    var copy = block.querySelector(".share-copy");
    var label = copy.querySelector("span");
    var text = label.textContent;
    copy.addEventListener("click", function () {
      var done = function () {
        label.textContent = block.getAttribute("data-done");
        setTimeout(function () { label.textContent = text; }, 2000);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(done, function () { window.prompt("", url); });
      } else {
        window.prompt("", url);
      }
    });
  });
})();

// Reviews and star ratings: one request to /api/reviews (tools/server/reviews_server.py) fills every game's block.
// The blocks stay hidden when the server doesn't answer.
(function () {
  var blocks = document.querySelectorAll(".reviews[data-game]");
  if (!blocks.length || !window.fetch) return;
  var lang = document.documentElement.lang === "tr" ? "tr-TR" : "en-GB";
  var fmt = function (template, values) {
    return template.replace(/\{(\w+)\}/g, function (_, key) { return values[key]; });
  };
  var starsHtml = function (value) {
    var span = document.createElement("span");
    span.className = "stars";
    span.setAttribute("aria-hidden", "true");
    var fill = document.createElement("i");
    fill.style.setProperty("--fill", (value / 5 * 100) + "%");
    span.appendChild(fill);
    return span;
  };
  var render = function (block, data) {
    var texts = JSON.parse(block.getAttribute("data-texts"));
    var avg = data.count ? data.average.toLocaleString(lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) : "";
    block.querySelector("summary .stars i").style.setProperty("--fill", (data.count ? data.average / 5 * 100 : 0) + "%");
    var avgEl = block.querySelector(".rv-avg");
    avgEl.textContent = avg;
    avgEl.title = data.count ? fmt(texts.out_of, { avg: avg }) : "";
    block.querySelector(".rv-count").textContent = data.count === 1 ? texts.count_one :
      data.count ? fmt(texts.count, { n: data.count.toLocaleString(lang) }) : "";
    var list = block.querySelector(".rv-list");
    list.textContent = "";
    if (!data.reviews.length) {
      var none = document.createElement("li");
      none.className = "rv-none";
      none.textContent = texts.none;
      list.appendChild(none);
    }
    data.reviews.forEach(function (r) {
      var li = document.createElement("li");
      var head = document.createElement("div");
      head.className = "rv-head";
      var stars = starsHtml(r.rating);
      var name = document.createElement("b");
      name.textContent = r.name;
      var label = document.createElement("span");
      label.className = "sr";
      label.textContent = r.rating === 1 ? texts.star_one : fmt(texts.star, { n: r.rating });
      var when = document.createElement("time");
      var date = new Date(r.time * 1000);
      when.dateTime = date.toISOString();
      when.textContent = date.toLocaleDateString(lang, { day: "numeric", month: "short", year: "numeric" });
      head.appendChild(stars); head.appendChild(label); head.appendChild(name); head.appendChild(when);
      li.appendChild(head);
      if (r.text) {
        var p = document.createElement("p");
        p.textContent = r.text;
        li.appendChild(p);
      }
      list.appendChild(li);
    });
    block.hidden = false;
  };
  var load = function () {
    return fetch("/api/reviews", { cache: "no-cache" })
      .then(function (response) { if (!response.ok) throw new Error(response.status); return response.json(); })
      .then(function (body) {
        Array.prototype.forEach.call(blocks, function (block) {
          var data = body.games && body.games[block.getAttribute("data-game")];
          if (data) render(block, data);
        });
      });
  };
  load().catch(function () {});

  Array.prototype.forEach.call(blocks, function (block) {
    var form = block.querySelector(".review-form");
    var status = form.querySelector(".form-status");
    var button = form.querySelector("button[type=submit]");
    var say = function (key, isError) {
      status.textContent = JSON.parse(block.getAttribute("data-texts"))[key];
      status.className = "form-status" + (isError ? " is-error" : " is-ok");
    };
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var data = {};
      Array.prototype.forEach.call(form.elements, function (field) {
        if (!field.name || (field.type === "radio" && !field.checked)) return;
        data[field.name] = field.value;
      });
      data.rating = parseInt(data.rating || "0", 10);
      if (!data.rating || !(data.name || "").trim()) { say("invalid", true); return; }
      button.disabled = true;
      say("sending", false);
      fetch(form.getAttribute("action"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) })
        .then(function (response) {
          return response.json().catch(function () { return {}; }).then(function (body) {
            if (response.ok) {
              say(body.result === "updated" ? "updated" : body.result === "held" ? "held" : "new", false);
              form.querySelector("textarea").value = "";
              return load().catch(function () {});
            }
            if (response.status === 429) say("limited", true);
            else if (body.error === "links") say("links", true);
            else if (response.status === 400) say("invalid", true);
            else say("error", true);
          });
        })
        .catch(function () { say("error", true); })
        .then(function () { button.disabled = false; });
    });
  });
})();
