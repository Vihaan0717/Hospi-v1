import React, { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { selectHcp, updateDraftHcp, createHcp, clearDraftHcp } from '../store/crmSlice';

export default function LogInteractionScreen() {
  const dispatch = useDispatch();
  const { hcps, selectedHcpId, draftHcp } = useSelector((state) => state.crm);
  const [activeTab, setActiveTab] = useState('log'); // 'log' or 'add'

  const handleAddHcp = async (e) => {
    e.preventDefault();
    await dispatch(createHcp(draftHcp));
    dispatch(clearDraftHcp());
    setActiveTab('log');
  };

  return (
    <div className="log-screen">
      <div className="tabs">
        <button 
          className={`tab-btn ${activeTab === 'log' ? 'active' : ''}`} 
          onClick={() => setActiveTab('log')}
        >
          Log Interaction
        </button>
        <button 
          className={`tab-btn ${activeTab === 'add' ? 'active' : ''}`} 
          onClick={() => setActiveTab('add')}
        >
          Add HCP Profile
        </button>
      </div>
      
      {activeTab === 'log' && (
        <div className="form-container">
          <h2 className="screen-title">Log HCP Interaction</h2>
          <h3 className="section-title">Interaction Details</h3>
          
          <div className="form-row">
            <div className="form-group">
              <label>HCP Name</label>
              <select 
                className="select-input"
                value={selectedHcpId || ''} 
                onChange={(e) => dispatch(selectHcp(Number(e.target.value)))}
              >
                <option value="">Search or select HCP...</option>
                {hcps.map(hcp => (
                  <option key={hcp.id} value={hcp.id}>{hcp.first_name} {hcp.last_name} - {hcp.hospital}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Interaction Type</label>
              <select className="select-input">
                <option value="Meeting">Meeting</option>
                <option value="Call">Call</option>
                <option value="Email">Email</option>
              </select>
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label>Date</label>
              <input type="date" className="date-input" />
            </div>
            <div className="form-group">
              <label>Time</label>
              <input type="time" className="time-input" />
            </div>
          </div>

          <div className="form-group">
            <label>Attendees</label>
            <input type="text" placeholder="Enter names or search..." />
          </div>

          <div className="form-group">
            <label>Topics Discussed</label>
            <textarea placeholder="Enter key discussion points..." rows={4} />
            <button type="button" className="voice-note-btn">
              🎤 Summarize from Voice Note (Requires Consent)
            </button>
          </div>

          <h3 className="section-title">Materials Shared / Samples Distributed</h3>
          
          <div className="materials-section">
            <div className="material-row">
              <label>Materials Shared</label>
              <button type="button" className="secondary-btn">🔍 Search/Add</button>
            </div>
            <p className="muted-text">No materials added</p>
            
            <div className="material-row">
              <label>Samples Distributed</label>
              <button type="button" className="secondary-btn">📦 Add Sample</button>
            </div>
            <p className="muted-text">No samples added</p>
          </div>

          <div className="form-group">
            <label>Observed/Inferred HCP Sentiment</label>
            <div className="radio-group">
              <label><input type="radio" name="sentiment" value="positive" /> Positive</label>
              <label><input type="radio" name="sentiment" value="neutral" defaultChecked /> Neutral</label>
              <label><input type="radio" name="sentiment" value="negative" /> Negative</label>
            </div>
          </div>

          <div className="form-group">
            <label>Outcomes</label>
            <textarea placeholder="Key outcomes or agreements..." rows={3} />
          </div>

          <div className="form-group">
            <label>Follow-up Actions</label>
            <textarea placeholder="Enter next steps or tasks..." rows={3} />
          </div>

          <h3 className="section-title">AI Suggested Follow-ups</h3>
          <ul className="ai-suggestions">
            <li><a href="#">Schedule follow-up meeting in 2 weeks</a></li>
            <li><a href="#">Send OncoBoost Phase III PDF</a></li>
            <li><a href="#">Add Dr. Sharma to advisory board invite list</a></li>
          </ul>
        </div>
      )}

      {activeTab === 'add' && (
        <div className="form-container">
          <h2 className="screen-title">Add New HCP Profile</h2>
          <form onSubmit={handleAddHcp}>
            <div className="form-row">
              <div className="form-group">
                <label>First Name</label>
                <input 
                  type="text" 
                  value={draftHcp.first_name || ''} 
                  onChange={(e) => dispatch(updateDraftHcp({ first_name: e.target.value }))}
                  required
                />
              </div>
              <div className="form-group">
                <label>Last Name</label>
                <input 
                  type="text" 
                  value={draftHcp.last_name || ''} 
                  onChange={(e) => dispatch(updateDraftHcp({ last_name: e.target.value }))}
                  required
                />
              </div>
            </div>
            
            <div className="form-group">
              <label>Hospital / Organization</label>
              <input 
                type="text" 
                value={draftHcp.hospital || ''} 
                onChange={(e) => dispatch(updateDraftHcp({ hospital: e.target.value }))}
              />
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Address</label>
                <input 
                  type="text" 
                  value={draftHcp.address || ''} 
                  onChange={(e) => dispatch(updateDraftHcp({ address: e.target.value }))}
                />
              </div>
              <div className="form-group">
                <label>Pincode</label>
                <input 
                  type="text" 
                  value={draftHcp.pincode || ''} 
                  onChange={(e) => dispatch(updateDraftHcp({ pincode: e.target.value }))}
                />
              </div>
            </div>

            <button type="submit" className="primary-btn" style={{ marginTop: '20px' }}>Save HCP Profile</button>
          </form>
        </div>
      )}
    </div>
  );
}
