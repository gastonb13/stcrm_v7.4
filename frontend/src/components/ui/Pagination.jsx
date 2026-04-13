export default function Pagination({ page, pageSize, total, onPageChange }) {
  const totalPages = Math.ceil(total / pageSize)
  if (totalPages <= 1) return null
  return (
    <div className="flex items-center justify-between mt-4">
      <p className="text-sm text-gray-500 dark:text-gray-400">
        {(page - 1) * pageSize + 1}-{Math.min(page * pageSize, total)} sur {total}
      </p>
      <div className="flex gap-2">
        <button onClick={() => onPageChange(page - 1)} disabled={page === 1} className="btn-secondary px-3 py-1.5 text-sm disabled:opacity-40">Precedent</button>
        <span className="flex items-center px-3 text-sm text-gray-600 dark:text-gray-300">{page} / {totalPages}</span>
        <button onClick={() => onPageChange(page + 1)} disabled={page === totalPages} className="btn-secondary px-3 py-1.5 text-sm disabled:opacity-40">Suivant</button>
      </div>
    </div>
  )
}