import React, { useState, useEffect } from 'react';
import axios from 'axios';

const Profile = () => {
    const [profile, setProfile] = useState({
        full_name: '',
        email: '',
        phone_number: '',
        resume_path: ''
    });
    const [resume, setResume] = useState(null);

    useEffect(() => {
        const fetchProfile = async () => {
            try {
                const token = localStorage.getItem('token');
                const response = await axios.get('/profile', {
                    headers: { 'x-access-token': token }
                });
                setProfile(response.data);
            } catch (error) {
                console.error(error);
            }
        };
        fetchProfile();
    }, []);

    const handleChange = (e) => {
        setProfile({ ...profile, [e.target.name]: e.target.value });
    };

    const handleFileChange = (e) => {
        setResume(e.target.files[0]);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            const token = localStorage.getItem('token');
            await axios.post('/profile', profile, {
                headers: { 'x-access-token': token }
            });
            alert('Profile updated successfully');
            fetchProfile();
        } catch (error) {
            console.error(error);
        }
    };

    const handleResumeUpload = async () => {
        const formData = new FormData();
        formData.append('resume', resume);
        try {
            const token = localStorage.getItem('token');
            await axios.post('/upload_resume', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                    'x-access-token': token
                }
            });
            alert('Resume uploaded successfully');
            fetchProfile();
        } catch (error) {
            console.error(error);
        }
    };

    return (
        <div>
            <h2>Profile</h2>
            <form onSubmit={handleSubmit}>
                <input
                    type="text"
                    name="full_name"
                    placeholder="Full Name"
                    value={profile.full_name}
                    onChange={handleChange}
                />
                <input
                    type="email"
                    name="email"
                    placeholder="Email"
                    value={profile.email}
                    onChange={handleChange}
                />
                <input
                    type="text"
                    name="phone_number"
                    placeholder="Phone Number"
                    value={profile.phone_number}
                    onChange={handleChange}
                />
                <button type="submit">Update Profile</button>
            </form>
            <h3>Upload Resume</h3>
            <input type="file" onChange={handleFileChange} />
            <button onClick={handleResumeUpload}>Upload</button>
            {profile.resume_path && <p>Current Resume: {profile.resume_path}</p>}
        </div>
    );
};

export default Profile;
