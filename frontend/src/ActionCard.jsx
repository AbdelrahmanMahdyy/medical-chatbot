const DoctorList = ({ doctors }) => (
  <ul>
    {doctors.map((d) => (
      <li key={d.doctor_id}>
        <b>{d.name}</b> <span className="ar">{d.name_ar}</span> · {d.specialty}, {d.branch}
      </li>
    ))}
  </ul>
)

function Body({ r }) {
  switch (r.action) {
    case 'book_appointment':
      return (
        <div className="booking">
          <div className="booking-title">Your appointment request</div>
          <dl>
            <dt>Doctor</dt><dd>{r.doctor_name} <span className="ar">{r.doctor_name_ar}</span></dd>
            <dt>Specialty</dt><dd>{r.specialty}</dd>
            <dt>Branch</dt><dd>{r.hospital}</dd>
            <dt>Available</dt><dd>{(r.available_days || []).join(', ')}</dd>
          </dl>
        </div>
      )
    case 'list_doctors':
      return (
        <>
          <p>{r.doctors.length} doctor(s){r.specialty && ` in ${r.specialty}`}{r.branch && ` at ${r.branch}`}</p>
          <DoctorList doctors={r.doctors} />
        </>
      )
    case 'list_specializations':
      return (
        <>
          <p>Specializations{r.branch && ` at ${r.branch}`}</p>
          <div className="chips">
            {r.specializations.map((s, i) => (
              <span className="chip" key={s}>{s} <span className="ar">{r.specializations_ar?.[i]}</span></span>
            ))}
          </div>
        </>
      )
    case 'list_branches':
      return (
        <ul>
          {r.branches.map((b) => (
            <li key={b.branch_id}><b>{b.name}</b> ({b.country}) · {b.address} · {b.phone}</li>
          ))}
        </ul>
      )
    case 'select_doctor':
      return (
        <>
          <p className="ar-aware">{r.prompt}</p>
          {r.options.length > 0 && <DoctorList doctors={r.options} />}
        </>
      )
    default:
      return (
        <>
          <p className="ar-aware">{r.prompt}</p>
          {r.options && <div className="chips">{r.options.map((o) => <span className="chip" key={o}>{o}</span>)}</div>}
        </>
      )
  }
}

export default function ActionCard({ response, debug }) {
  return (
    <>
      {debug && <div className="tag">{response.action}</div>}
      <Body r={response} />
    </>
  )
}
