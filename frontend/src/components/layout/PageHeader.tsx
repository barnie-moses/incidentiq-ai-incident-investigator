export function PageHeader({ title, description }: { title: string; description: string }) {
  return (
    <header className="mb-8">
      <h1 className="page-title">{title}</h1>
      <p className="mt-3 max-w-3xl text-muted-foreground">{description}</p>
    </header>
  )
}
