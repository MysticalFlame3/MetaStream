import { useEffect, useState } from 'react'
import './App.css'

function App() {
  const [leads, setLeads] = useState([]);

  useEffect(() => {
    const eventSource = new EventSource("http://localhost:8000/stream");

    eventSource.onmessage = (event) => {
      const newLead = JSON.parse(event.data);
      
      setLeads((prevLeads) => [newLead, ...prevLeads]);
    };

    return () => {
      eventSource.close();
      console.log("SSE Connection closed to prevent memory leaks.");
    };
  }, []); 

  return (
    <div className="dashboard-container">
      <header className="header">
        <h1>Meta Lead CRM ⚡</h1>
        <div className="status-badge">
          <span className="pulse-dot"></span> Live Stream Active
        </div>
      </header>

      <div className="leads-grid">
        {leads.length === 0 ? (
          <div className="empty-state">Waiting for new leads...</div>
        ) : (
          leads.map((lead, index) => {
            const getField = (name) => {
              const field = lead.field_data?.find(f => f.name === name);
              return field ? field.values[0] : "N/A";
            };

            return (
              <div key={index} className="lead-card slide-in">
                <div className="card-header">
                  <h3>{getField("full_name")}</h3>
                  <span className="time">{new Date(lead.created_time).toLocaleTimeString()}</span>
                </div>
                <div className="card-body">
                  <p>📧 {getField("email")}</p>
                  <p className="lead-id">Lead ID: {lead.id}</p>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  )
}

export default App
