---
title: "Two Banks Failed at Once. Neither Said a Word."
date: 2026-12-12T00:00:00Z
description: "Is your bank hemorrhaging cash over a dead login button? Two silent failures, a useless support call, and the ten-minute fix nobody ships."
tags: ["webdev", "javascript", "html", "progressive-enhancement", "accessibility"]
draft: false
---

This morning I tried logging into two different bank accounts and was hit with a surprise.

Bank 1 sat there and did nothing. I entered my username and password, pressed the button, and the page just sat there. Repeated attempts changed nothing. Developer tools showed no failed request I could act on. I cleared the cache out of habit, which also changed nothing.

Bank 2 was sort of successful, then left me on an empty white page that no amount of refreshing would fix.

Out of frustration I even called tech support. The answer was did you try the app, followed by an article about using the VPN. Neither had anything to do with a login button that never fired.

Had I been hacked? No. I realized my browser JavaScript was disabled from some testing the night before.

[`<noscript>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Element/noscript) has been around [since HTML 4.0 in 1997](https://www.w3.org/TR/html40/interact/scripts.html#h-18.3.1), almost 30 years, and hardly anyone uses it. This week it would have saved me an hour.

Both banks had assumed JavaScript would always run, and neither had a fallback message when it did not.

## 1. Two banks, two silent failures

The details matter because they are so common.

Bank 1 used a JavaScript bound submit handler with no plain form action behind it. Without JavaScript, the button was decoration. There was no error because from the browser perspective nothing had been asked to happen.

Bank 2 did a little more, then stopped halfway. It served the app shell and waited for a client bundle to hydrate the account view. The bundle never ran, so the shell stayed blank. Again, no error, because the failure mode was never coded as a state. A web that leads to a blank page is a dead end.

In both cases the missing piece was not fancy progressive enhancement. It was one sentence: this page needs JavaScript to continue, or better, here is the limited version that works without it.

## 2. Do not ship a flow that leads to a dead end

Login is the worst place for a silent failure. It is the one flow where the user is already anxious, already time constrained, and already primed to suspect an attack.

A login page without JavaScript should do three things:

* Say plainly when scripting is off
* Preserve a working path if one exists, usually a plain HTML form post
* Never leave the user staring at a dead button or a blank shell

That is exactly what `noscript` is for. Per spec it only renders when scripting is disabled or unsupported for that page. It does not render when scripting is enabled but a bundle fails to download, gets blocked, or crashes at runtime. That distinction matters, and it is why the working form matters more than the message.

### What good looks like

Good is boring. A short notice at the top of the form, in plain HTML, styled to match the page. No modal, no redirect to a help article, no console only warning.

Something like: JavaScript is off, so sign in cannot continue on this page. This login requires scripting to run. Turn it back on to continue.

That is an immediate fail, and it should look like one. Do not leave the dead form on screen next to that message.

The user now has a mental model. The developer now has fewer support tickets that start with your site is broken.

There is irony here. Many teams preach accessibility standards, audit contrast ratios and ARIA roles and focus order, then ship a login that says nothing at all when scripting is unavailable. That is still an accessibility failure, just one that never shows up in the audit. A screen reader user, a keyboard only user, or anyone on a constrained device hits the same dead button I hit. `noscript` is accessibility work in its cheapest form.

## 3. The minimal pattern that still works

The durable pattern is a real form first, then enhancement on top.

Serve a form with a real `action` and method `post`, with labels and inputs that submit without any script. Then add JavaScript to intercept the submit for validation, nicer errors, or a fetch based flow. If the enhancement script fails, the form still posts.

Neither bank did this. Here is what a working version would have looked like. With this code, I would still have been able to sign in. Inside that fixed page, `noscript` covers one specific gap, scripting disabled or unsupported at page load:

```html
<form action="/login" method="post">
  <label for="user">Username</label>
  <input id="user" name="user" autocomplete="username" required>
  <label for="pass">Password</label>
  <input id="pass" name="pass" type="password" autocomplete="current-password" required>
  <button type="submit">Sign in</button>
  <noscript>
    <p class="notice">JavaScript is disabled. You can still sign in. Inline validation and passkey options are unavailable in this mode.</p>
  </noscript>
</form>
```

Nothing here is clever. That is the point. The form itself still posts in [Lynx](https://github.com/jzombie/docker-lynx), in a locked down corporate browser, and during that brief window when your CDN bundle 404s after a deploy. Note the `noscript` notice itself will not render in those bundle failure cases when scripting is still enabled. The postable form is what saves you there, which is why it comes first.

That notice is honest only because this form has a real action behind it. The banks had no such path, which is why their only honest message was the hard stop in [section 2](#2-do-not-ship-a-flow-that-leads-to-a-dead-end).

If you truly cannot offer a no script path, for example because the flow requires WebCrypto or WebAuthn, then `noscript` should say that directly and point to an alternative, such as a phone number or a lite domain. A clear dead end beats a mysterious one.

For a login that genuinely requires JavaScript, do not rely on `noscript` alone. That fallback pattern is one way to start, but the preferred solution is to not put the form in the HTML at all. Render the fallback in the HTML by default, let React render the form only after boot, and let the booted bundle remove the fallback. That is what catches the 79.5 percent case where scripting is enabled but the bundle never arrives:

```html
<div id="root"></div>
<div id="login-fallback" class="reveal-slow">
  <p>Sign in did not load. Check that JavaScript is on, then try again or use the app.</p>
</div>
<noscript>
  <p>Sign in needs JavaScript. Turn it on to continue, or use the app or phone line.</p>
</noscript>
```

```css
@media (scripting: none) {
  #login-fallback { display: none; }
}
.reveal-slow { opacity: 0; visibility: hidden; animation: show 0.3s forwards; animation-delay: 3s; }
@keyframes show { to { opacity: 1; visibility: visible; } }
```

```jsx
function LoginForm() {
  useEffect(() => {
    document.getElementById("login-fallback")?.remove();
  }, []);

  function handleSubmit(e) {
    e.preventDefault();
  }

  return (
    <form method="post" onSubmit={handleSubmit}>
      <label>Username<input name="user" autoComplete="username" required /></label>
      <label>Password<input name="pass" type="password" autoComplete="current-password" required /></label>
      <button type="submit">Sign in</button>
    </form>
  );
}

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(<LoginForm />);
}
```

With scripting disabled, the root stays empty, the stylesheet hides the delayed fallback, and only the `noscript` notice shows. The dead button never exists in the DOM. With scripting enabled but the bundle failed, the delayed fallback surfaces after a few seconds instead of a blank shell. On a normal load, React renders the form and the effect removes the fallback before the delay ends, so there is no flicker and screen readers never hear it. The fallback survives if mount throws, because removal happens only inside the mounted effect. The rule lives in an external stylesheet, so it stays valid HTML and passes a strict CSP without unsafe inline styles. Credentials never hit a default GET, because the submit handler prevents it and the form posts.

The rule is absolute. A form that requires JavaScript to submit should not even render if JavaScript is not enabled. Period. Render the notice instead. Do not render a dead button and hope the user figures it out.

## 4. What a silent login failure actually costs

Most users have JavaScript on. That misses the point in three ways.

First, disabled is not the only failure. Scripts fail to download, get blocked by extensions, crash on low memory phones, or get stopped by a corporate policy. Crucially, `noscript` does not render in those cases. Only a real postable form saves you there.

![Nearly 80 percent of non-JavaScript visits never trigger a noscript tag](noscript-blind-spot.svg)

The numbers above come from the [GOV.UK beacon study from October 2013](https://gds.blog.gov.uk/2013/10/21/how-many-people-are-missing-out-on-javascript-enhancement/): 509,314 base requests, 503,872 with script, 1,113 with noscript, 4,329 with neither. The 0.85 percent bucket is noisy by the author admission and includes abandonment and pre-load, but the split has held as a caution. The weight numbers are [HTTP Archive Web Almanac 2025, Page Weight](https://almanac.httparchive.org/en/2025/page-weight): median desktop home page JavaScript 697 KB against HTML 22 KB, 31.7 times heavier, with 2,003 KB at the 90th percentile.

Second, critical flows amplify small failure rates. At one million monthly logins, even a one in a thousand script failure rate produces a thousand confused users blaming your backend. Those users do not file careful bug reports. Many quietly decide the bank feels broken and move their money, which is why the churn figure in the chart below belongs in this section.

Third, the fix is cheap. A `noscript` block and a real form action take minutes to add and almost never need maintenance. Compare that to the debugging session I ran on myself: devtools, cache clear, second bank, second failure, slow realization.

![Silent login failures can cost 37K to 373K a year in support calls alone](silent-login-cost.svg)

That model is illustrative, not a direct measurement of JavaScript failures. It applies the [Lightico survey of 1,329 US consumers](https://www.lightico.com/blog/new-survey-banks-are-losing-business-due-to-bulky-security-measures), where 23 percent call support and 46 percent retry after an access issue, to a 0.1 percent conservative and a 1.0 percent empirical failure rate, at the [Gartner February 2024 median of $13.50 per assisted contact versus $1.84 self-service](https://www.gartner.com/en/documents/5164231). The ~33 percent churn figure is [YUJ Designs Mobile Banking UX, June 2026](https://www.yujdesigns.com/blog/mobile-banking-ux/), agency cited research. The historical 1.0 percent web rate pairs GOV.UK 2013 with BuzzFeed engineer Ian Feather in 2018, about 13 million failed script requests per month.

What I hate is a login form that does not work. When two banks fail at the same time, JavaScript being off is the last thing on my mind. My first thought is that something large has failed, a wide outage or a coordinated attack on the financial system. That fear is the real cost of silence.

I reenabled JavaScript and both banks worked. That is not a satisfying resolution. A bank should tell me it needs scripting before I start troubleshooting my own machine.

You could critique this post and find more accessibility work to do, and my own properties surely have their own gaps. Fair. The point is narrower. I am not pretending to give you financial access and then handing you a blank screen with no recourse.

Think like a plumber chasing a leak. Every silent failure is pressure escaping where you are not watching. Use the tag. Say what is happening. Leave a working path when you can. Own your errors. Nobody should ever stare at a white screen or a login button that just does not work. Trace every failure mode until there is nowhere left for users to disappear.
