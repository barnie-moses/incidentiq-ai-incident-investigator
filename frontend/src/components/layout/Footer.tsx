export function Footer() {
  return (
    <footer className="border-t px-5 py-5 text-sm text-muted-foreground md:px-8">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-center gap-x-8 gap-y-3 text-center font-bold text-foreground">
        <p>
          Dataset: <a className="focus-ring rounded-sm text-link hover:underline" href="https://github.com/logpai/loghub">Loghub</a>
        </p>
        <p>
          Project: <a className="focus-ring rounded-sm text-link hover:underline" href="https://github.com/barnie-moses/incidentiq-ai-incident-investigator">IncidentIQ on GitHub</a>
        </p>
      </div>
    </footer>
  )
}
