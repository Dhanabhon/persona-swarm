<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ArrowRight, ArrowUpRight, BookOpen, CheckCheck, CircleAlert, CircleCheck,
    Download, Globe, History, Info, LoaderCircle, Package, RefreshCw,
    Settings2, ShieldCheck, Stethoscope, Terminal, Trash2, UserRound, X
  } from '@lucide/svelte';
  import robot from '../../guide/robot.svg';
  import fontLicense from '../../skills/persona-swarm/assets/fonts/OFL.txt?raw';
  import { english, thai } from './copy';
  import {
    apply, diagnose, failure, formatBytes, openLink, platformName, saveLanguage, status,
    type Action, type Agent, type Backup, type Failure, type Language, type LanguagePreference,
    type Paused, type Status, type View
  } from './manager';

  const menu = [
    { id: 'install', icon: Download },
    { id: 'manage', icon: Settings2 },
    { id: 'diagnostics', icon: Stethoscope }
  ] as const;
  const languages = ['th', 'en'] as const;
  let { preference }: { preference: LanguagePreference } = $props();
  let language = $derived(preference.language);
  let languageWarning = $state(false);
  let blocked = $state<Paused>();
  let cleanupFinished = $state(false);
  let languageRevision = 0;
  let text = $derived(language === 'th' ? thai : english);
  let page = $state<View>('install');
  let info = $state<Status>();
  let selected = $state<string[]>([]);
  let runtime = $state<'bundled' | 'existing'>('bundled');
  let executable = $state('');
  let trust = $state(false);
  let job = $state<Action | 'diagnose' | 'status' | null>('status');
  let completed = $state<Action | null>(null);
  let error = $state<Failure>('');
  let report = $state<Awaited<ReturnType<typeof diagnose>>>();
  let request = $state<Action>('install');
  let dialog: HTMLDialogElement;
  let about: HTMLDialogElement;
  let content: HTMLElement;

  const usable = (agent: Agent) => agent.state === 'managed' || agent.state === 'available';
  let agents = $derived(info?.agents ?? []);
  let managed = $derived(agents.filter(a => a.state === 'managed'));
  let chosen = $derived(agents.filter(a => selected.includes(a.id)));
  let ready = $derived(!job && chosen.length > 0);
  let canRestore = $derived(ready && chosen.every(a =>
    a.state === 'managed' && a.canRollback && a.previous?.available));
  let protectedCopies = $derived(agents.filter(a => !usable(a)));
  let hasExisting = $derived(protectedCopies.some(a => a.state === 'conflict'));
  let hasEdits = $derived(protectedCopies.some(a => a.state === 'modified'));
  let isWindows = $derived(info?.platform.toLowerCase().includes('windows'));
  let validPath = $derived(!executable.trim().split(/[\\/]/).includes('..') && (isWindows ? /^[a-z]:[\\/]/i.test(executable.trim()) : executable.trim().startsWith('/')));
  let canInstall = $derived(ready && info?.payloadReady && chosen.every(usable) &&
    (runtime === 'bundled' || validPath));
  let fileSize = $derived(info ? formatBytes(info.skillBytes * chosen.length +
    (runtime === 'bundled' ? info.runtimeBytes : 0)) : '');
  let needsTrust = $derived(request === 'install' ? runtime === 'existing'
    : request === 'rollback' && chosen.some(a => a.previous?.bundled === false));

  $effect(() => {
    document.documentElement.lang = language;
  });

  async function selectLanguage(lang: Language) {
    const revision = ++languageRevision;
    let saved = true;
    try {
      await saveLanguage(lang, preference.session, revision);
    } catch {
      saved = false;
    }
    // A previous click may finish after a newer selection or a newer error.
    if (revision !== languageRevision) return;
    language = lang;
    languageWarning = !saved;
    if (!saved) content?.scrollTo(0, 0);
  }

  function navigate(next: View) {
    page = next;
    selected = next === 'diagnostics' && managed[0] ? [managed[0].id] : [];
    report = undefined;
    completed = null;
    cleanupFinished = false;
    error = '';
    content?.scrollTo(0, 0);
  }

  function isBlocking(reason: Failure): reason is Paused {
    return typeof reason !== 'string' && (reason.kind === 'recovery' || reason.kind === 'cleanup');
  }

  function showError(reason: Failure) {
    if (isBlocking(reason)) {
      // A stale snapshot cannot be used for another action. Only a successful
      // status scan may clear this warning, even if the user switches views.
      blocked = reason;
      info = undefined;
      navigate(page);
    } else {
      error = reason;
    }
    content?.scrollTo(0, 0);
  }

  function useBundled() {
    const targets = chosen.filter(usable).map(a => a.id);
    navigate('install');
    selected = targets;
    runtime = 'bundled';
    trust = false;
  }

  function reveal(element: HTMLElement) {
    element.scrollIntoView({ block: 'nearest' });
  }

  async function refresh() {
    job = 'status';
    error = '';
    try {
      info = await status();
      navigate(page);
      cleanupFinished = blocked?.kind === 'cleanup';
      blocked = undefined;
      return true;
    } catch (reason) {
      info = undefined;
      navigate(page);
      showError(failure(reason));
      return false;
    } finally {
      job = null;
    }
  }

  function review(action: Action) {
    if (job || !chosen.length) return;
    request = action;
    trust = false;
    dialog.showModal();
  }

  async function confirm() {
    if (!ready || (request === 'rollback' && !canRestore) || (needsTrust && !trust)) return;
    job = request;
    error = '';
    try {
      info = await apply(request, chosen, runtime === 'bundled' ? null : executable.trim(), trust);
      navigate(request === 'uninstall' && !managed.length ? 'install' : 'manage');
      completed = request;
    } catch (cause) {
      const reason = failure(cause);
      if (isBlocking(reason)) {
        showError(reason);
        return;
      }
      // Keep any new recovery error from the scan instead of replacing it
      // with the original action error.
      const targets = chosen.map(a => a.id);
      if (!(await refresh())) return;
      if (page === 'install' && typeof reason !== 'string' && 'packages' in reason) {
        selected = agents.filter(a => targets.includes(a.id) && usable(a)).map(a => a.id);
      }
      showError(reason);
    } finally {
      job = null;
      dialog.close();
    }
  }

  async function check() {
    if (!ready) return;
    job = 'diagnose';
    report = undefined;
    error = '';
    try {
      report = await diagnose(chosen[0].id);
    } catch (reason) {
      showError(failure(reason));
    } finally {
      job = null;
    }
  }

  async function open(target: 'guide-en' | 'guide-th' | 'releases') {
    about.close();
    try {
      await openLink(target);
    } catch (reason) {
      showError(failure(reason));
    }
  }

  onMount(() => { void refresh(); });
</script>

{#snippet backupInfo(backup: Backup)}
  <span class="backup">
    <span class={['badge', backup.available ? 'success' : 'warn']}>{text.previous} v{backup.version}</span>
    <span>{backup.bundled ? text.bundled : text.existing}</span>
    <code>{backup.python}</code>
    {#if !backup.available}
      <span class="invalid">{backup.bundled ? text.unavailableBundled : text.unavailableExternal}</span>
    {/if}
  </span>
{/snippet}

{#snippet agentRow(agent: Agent)}
  <label class={['agent flex items-center gap-3', {active: selected.includes(agent.id), locked: !usable(agent)}]}>
    {#if page === 'diagnostics'}
      <input type="radio" name="diagnostic" value={agent.id} checked={selected.includes(agent.id)} disabled={!!job}
        onchange={() => { selected = [agent.id]; report = undefined; error = ''; }} />
    {:else}
      <input type="checkbox" checked={selected.includes(agent.id)} disabled={!!job || !usable(agent)}
        onchange={event => selected = event.currentTarget.checked ? [...selected, agent.id] : selected.filter(id => id !== agent.id)} />
    {/if}
    <span class="flex-1 min-w-0">
      <span class="flex flex-wrap items-center gap-x-3">
        <strong>{agent.name}</strong>
        {#if page === 'install'}
          <small class={['hint', {found: agent.detected}]}>
            {agent.detected ? text.detected : text.unknown}
          </small>
        {:else if agent.version}
          <small>v{agent.version}</small>
        {/if}
      </span>
      <code>{agent.path}</code>
      {#if page !== 'install' && agent.python}
        <code>{agent.bundled ? text.bundled : text.existing} · {agent.python}</code>
      {/if}
      {#if page === 'manage' && agent.previous}
        {@render backupInfo(agent.previous)}
      {/if}
    </span>
    {#if page === 'install'}
      <span class={['badge', {warn: !usable(agent), success: agent.state === 'managed'}]}>
        {text.states[agent.state]}
      </span>
    {/if}
  </label>
{/snippet}

{#snippet protectedHelp()}
  {#if protectedCopies.length}
    <section class="notice protected-help">
      <ShieldCheck size={18} />
      <div class="min-w-0 flex-1">
        <strong>{text.protected} · {protectedCopies.map(a => a.name).join(', ')}</strong>
        {#if hasExisting}
          <p>{page === 'install' ? text.keepCurrent : text.managedOnly}</p>
          <div class="commands">
            <span>Codex <code>$persona-swarm doctor</code></span>
            <span>Claude Code / Cursor <code>/persona-swarm doctor</code></span>
          </div>
          <details><summary>{text.migration}</summary><p>{text.steps}</p></details>
        {/if}
        {#if hasEdits}<p>{text.modifiedHint}</p>{/if}
      </div>
    </section>
  {/if}
{/snippet}

<div class="shell">
  <header class="flex items-center justify-between gap-4">
    <div class="brand flex items-center gap-2">
      <img src={robot} width="34" height="34" alt="" />
      <strong>Persona <span>Swarm</span></strong>
      <span class="subtitle">Manager</span>
    </div>
    <div class="flex items-center gap-4">
      <button class="link" onclick={() => open(language === 'th' ? 'guide-th' : 'guide-en')}>
        <BookOpen size={17} />{text.guide}<ArrowUpRight size={15} />
      </button>
      <div class="flex items-center gap-2">
        <Globe size={17} />
        <div class="languages flex" role="group" aria-label="ภาษา / Language">
          {#each languages as lang}
            <button lang={lang} aria-pressed={language === lang} onclick={() => selectLanguage(lang)}>
              {lang.toUpperCase()}
            </button>
          {/each}
        </div>
      </div>
    </div>
  </header>
  <aside class="flex flex-col">
    <nav aria-label={text.menu} class="grid gap-1">
      {#each menu as item}
        <button aria-current={page === item.id ? 'page' : undefined}
          onclick={() => navigate(item.id)} disabled={!!job}>
          <item.icon size={19} />{text.views[item.id]}
        </button>
      {/each}
    </nav>
    <div class="mt-auto grid gap-1">
      <button onclick={() => open('releases')}>
        <ArrowUpRight size={18} />{text.releases}
      </button>
      <button onclick={() => about.showModal()}>
        <Info size={18} />{text.about}
      </button>
      {#if info}
        <div class="version">
          <div>{platformName(info.platform)}</div>
          <span>v{info.version}</span>
        </div>
      {/if}
    </div>
  </aside>
  <main bind:this={content} aria-busy={!!job}>
    <div class="flex items-start gap-3 justify-between">
      <div>
        <h1>{text.titles[page]}</h1>
        <p class="intro">{text.intros[page]}</p>
      </div>
      <button class="secondary" disabled={!!job} onclick={refresh}>
        <RefreshCw size={16} class={job === 'status' ? 'animate-spin' : ''} />{text.rescan}
      </button>
    </div>
    {#if blocked}
      <div class="notice danger" role="alert" data-blocked={blocked.kind}>
        <CircleAlert size={18} />
        <div class="min-w-0 flex-1">
          {#if blocked.removed?.length}
            <div>{text.removedAgents} {blocked.removed.join(', ')}</div>
          {/if}
          <strong>{blocked.kind === 'cleanup' ? text.cleanup : text.recoveryPaused}</strong>
          <pre>{blocked.detail}</pre>
        </div>
      </div>
    {:else if cleanupFinished || info?.recovered}
      <div class="notice positive" role="status" data-recovered>
        <CircleCheck size={18} /><span>{cleanupFinished ? text.cleanupFinished : text.recovered}</span>
      </div>
    {/if}
    {#if languageWarning}
      <div class="notice warning" data-language-warning role="alert">
        <CircleAlert size={18} /><span>{text.languageWarning}</span>
      </div>
    {/if}
    {#if error}
      <div role="alert" class="notice danger">
        <CircleAlert size={18} />
        <div class="min-w-0 flex-1">
          {#if typeof error === 'string'}
            <strong>{text.error}</strong><pre>{error}</pre>
          {:else if !('packages' in error)}
            <strong>{text.backupChanged}</strong><pre>{error.detail}</pre>
          {:else}
            <strong>{error.kind === 'launcher' ? text.launcher : error.packages.length ? text.missing : text.pythonFailure}</strong>
            {#if error.packages.length}
              <ul class="pins">
                {#each error.packages as pin}<li><code>{pin}</code></li>{/each}
              </ul>
            {/if}
            <p class="mt-2">{error.kind === 'launcher' ? text.launcherHelp : text.pythonHelp}</p>
            {#if info?.payloadReady && ((page === 'install' && runtime === 'existing') ||
              (page === 'diagnostics' && chosen[0] && !chosen[0].bundled))}
              <div class="flex flex-wrap items-center gap-2 mt-3">
                <button class="secondary" onclick={useBundled} disabled={!!job}>{text.fallback}</button>
                <small>{text.fallbackHint}</small>
              </div>
            {/if}
            <details><summary>{text.detail}</summary><pre>{error.detail}</pre></details>
          {/if}
        </div>
        <button aria-label={text.close} onclick={() => error = ''}><X size={18} /></button>
      </div>
    {/if}
    {#if completed}
      <div role="status" class="notice positive">
        <CircleCheck size={18} />
        <span class="flex-1">{text.done[completed]} {completed !== 'uninstall' ? text.restart : ''}</span>
        <button aria-label={text.close} onclick={() => completed = null}><X size={18} /></button>
      </div>
    {/if}
    {#if !info}
      {#if job}
        <div class="empty" role="status"><LoaderCircle class="animate-spin" />{text.working.status}</div>
      {:else}
        <button class="primary mt-5" onclick={refresh}>{text.retry}</button>
      {/if}
    {:else if page === 'install'}
      {#if !info.payloadReady}
        <div class="notice warning" role="alert">
          <CircleAlert size={18} /><span>{text.unavailable}</span>
        </div>
      {/if}
      <fieldset>
        <legend>{text.agents}</legend>
        <div class="agent-list">
          {#each agents as agent (agent.id)}
            {@render agentRow(agent)}
          {/each}
        </div>
        <p class="sub">{text.agentHint}</p>
        {@render protectedHelp()}
      </fieldset>
      <fieldset>
        <legend>{text.runtime}</legend>
        <div class="grid grid-cols-2 gap-3">
          <label class={['choice', {active: runtime === 'bundled'}]}>
            <input type="radio" name="runtime" bind:group={runtime} value="bundled" disabled={!!job} />
            <span>{text.bundled}</span>
            <small class="recommend">{text.recommended}</small>
          </label>
          <label class={['choice', {active: runtime === 'existing'}]}>
            <input type="radio" name="runtime" bind:group={runtime} value="existing" disabled={!!job} />
            {text.existing}
          </label>
        </div>
        {#if runtime === 'existing'}
          <p class="sub">{text.existingHint}</p>
          <label class="path" {@attach reveal}>
            <span>{text.path}</span>
            <input type="text" autocomplete="off" spellcheck="false" bind:value={executable}
              disabled={!!job} aria-invalid={!!executable && !validPath}
              placeholder={isWindows ? 'C:\\Python313\\python.exe' : '/path/to/.venv/bin/python'} />
          </label>
          {#if executable && !validPath}<p class="sub invalid">{text.pathHint}</p>{/if}
        {:else}
          <p class="sub flex items-start gap-2"><ShieldCheck size={17} />{text.bundledHint}</p>
        {/if}
      </fieldset>
    {:else if !managed.length}
      <div class="empty">
        <Package size={32} />{text.noManaged}
        <button class="secondary" onclick={() => navigate('install')} disabled={!!job}>{text.start}<ArrowRight size={16} /></button>
      </div>
    {:else}
      <fieldset>
        <legend>{page === 'manage' ? text.agents : text.pickAgent}</legend>
        <div class="agent-list">
          {#each managed as agent (agent.id)}
            {@render agentRow(agent)}
          {/each}
        </div>
        <p class="sub">{page === 'manage' ? text.restoreHint : text.checkHint}</p>
      </fieldset>
      {#if report}
        <div class={['notice', report.ok ? 'positive' : 'danger']} role="status" {@attach reveal}>
          <Terminal size={19} />
          <div class="min-w-0 flex-1">
            <strong>{report.ok ? text.passed : text.failed}</strong>
            <code>{report.python}</code>
            <details><summary>{text.report}</summary><pre>{report.raw}</pre></details>
          </div>
        </div>
      {/if}
    {/if}
    {#if page !== 'install'}{@render protectedHelp()}{/if}
  </main>
  <footer class="flex gap-4 items-center justify-between">
    <div class="min-w-0">
      <div class="flex items-center gap-2">
        <UserRound size={17} />
        <strong>{text.scope}</strong>
      </div>
      {#if info && (page === 'install' || managed.length)}
        <small role="status">
          {#if job}{text.working[job]}
          {:else if !chosen.length}{text.select}
          {:else}
            {text.selected} {chosen.length}
            {#if page === 'install' && info.payloadReady} · {text.files} {fileSize}{/if}
          {/if}
        </small>
      {/if}
    </div>
    {#if info && page === 'install'}
      <button class="primary" disabled={!canInstall} onclick={() => review('install')}>
        {text.inspect}<ArrowRight size={18} />
      </button>
    {:else if managed.length && page === 'manage'}
      <div class="flex gap-2">
        <button class="secondary" disabled={!canRestore} onclick={() => review('rollback')}>
          <History size={17} />{text.restore}
        </button>
        <button class="secondary destructive" disabled={!ready} onclick={() => review('uninstall')}>
          <Trash2 size={17} />{text.remove}
        </button>
      </div>
    {:else if managed.length}
      <button class="primary" disabled={!ready} onclick={check}>
        {#if job === 'diagnose'}<LoaderCircle size={17} class="animate-spin" />{:else}<CheckCheck size={17} />{/if}
        {text.check}
      </button>
    {/if}
  </footer>
</div>

<dialog bind:this={dialog} aria-labelledby="review-title" oncancel={event => { if (job) event.preventDefault(); }}>
  <h2 id="review-title">{text.titlesConfirm[request]}</h2>
  <p class="intro">{request === 'install' ? text.installNotice : request === 'rollback' ? text.restoreNotice : text.removeNotice}</p>
  <div class="summary">
    {#each chosen as agent}
      <div>
        <strong>{agent.name}</strong><code>{agent.path}</code>
        {#if request === 'rollback' && agent.previous}
          {@render backupInfo(agent.previous)}
        {/if}
      </div>
    {/each}
    {#if info && request === 'install'}
      <div>
        <strong>{runtime === 'bundled' ? text.sharedRuntime : text.existing}</strong>
        <code>{runtime === 'bundled' ? info.runtimePath : executable.trim()}</code>
      </div>
      <div class="flex justify-between gap-4"><strong>{text.files}</strong>{fileSize}</div>
    {/if}
  </div>
  {#if needsTrust}
    <label class="flex items-start gap-2 mb-5">
      <input class="mt-1" type="checkbox" disabled={!!job} bind:checked={trust} />
      {request === 'rollback' ? text.restoreTrust : text.trust}
    </label>
  {/if}
  <div class="flex gap-3 justify-end items-center">
    <button disabled={!!job} class="secondary" onclick={() => dialog.close()}>
      {request === 'uninstall' ? text.keep : text.cancel}
    </button>
    <button disabled={!!job || (needsTrust && !trust)} class={['primary', {remove: request === 'uninstall'}]} onclick={confirm}>
      {#if job}<LoaderCircle size={17} class="animate-spin" />{text.working[job]}
      {:else}{text.confirm[request]}{/if}
    </button>
  </div>
</dialog>

<dialog bind:this={about} aria-labelledby="about-title">
  <div class="flex justify-between items-center gap-2">
    <h2 id="about-title">Persona Swarm Manager</h2>
    <button aria-label={text.close} onclick={() => about.close()}><X size={20} /></button>
  </div>
  {#if info}
    <p class="intro">{text.version} {info.version} · {info.platform}</p>
  {/if}
  <p class="my-5">{text.updateHint}</p>
  <button class="secondary" onclick={() => open('releases')}>{text.update}<ArrowUpRight size={17} /></button>
  <details><summary>{text.font}</summary><pre>{fontLicense}</pre></details>
</dialog>
