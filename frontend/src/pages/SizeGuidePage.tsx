export default function SizeGuidePage() {
  const measurements = [
    { size: 'XS', chest: '32–33"', waist: '24–25"', hips: '34–35"' },
    { size: 'S',  chest: '34–35"', waist: '26–27"', hips: '36–37"' },
    { size: 'M',  chest: '36–37"', waist: '28–29"', hips: '38–39"' },
    { size: 'L',  chest: '38–40"', waist: '30–32"', hips: '40–42"' },
    { size: 'XL', chest: '41–43"', waist: '33–35"', hips: '43–45"' },
    { size: 'XXL',chest: '44–46"', waist: '36–38"', hips: '46–48"' },
  ]
  return (
    <div className="min-h-screen">
      <div className="container-lg py-16 max-w-2xl">
        <h1 className="font-serif text-4xl font-semibold text-brand-950 mb-2">Size Guide</h1>
        <p className="text-brand-500 mb-8">All measurements in inches. If between sizes, we recommend sizing up.</p>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-brand-200">
                {['Size','Chest','Waist','Hips'].map(h => (
                  <th key={h} className="text-left py-3 pr-6 text-xs uppercase tracking-widest text-brand-500 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {measurements.map((row, i) => (
                <tr key={row.size} className={`border-b border-brand-100 ${i % 2 === 0 ? '' : 'bg-brand-50'}`}>
                  <td className="py-3 pr-6 font-medium text-brand-950">{row.size}</td>
                  <td className="py-3 pr-6 text-brand-600">{row.chest}</td>
                  <td className="py-3 pr-6 text-brand-600">{row.waist}</td>
                  <td className="py-3 pr-6 text-brand-600">{row.hips}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-8 p-4 bg-brand-50 text-sm text-brand-600">
          <p className="font-medium text-brand-950 mb-1">How to measure</p>
          <p><strong>Chest:</strong> Measure around the fullest part of your chest, keeping the tape horizontal.</p>
          <p className="mt-1"><strong>Waist:</strong> Measure around your natural waist, about 1 inch above your navel.</p>
          <p className="mt-1"><strong>Hips:</strong> Measure around the fullest part of your hips, about 8 inches below your waist.</p>
        </div>
      </div>
    </div>
  )
}
