export default function ErrorMessage({ error, children }) {
  return (
    <div className="card border-red-400/40 text-center text-red-200">
      {children || (error && error.message) || 'Something went wrong.'}
    </div>
  )
}
