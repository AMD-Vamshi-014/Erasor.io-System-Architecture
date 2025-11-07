import React from 'react';
import { Link } from 'react-router-dom';

const Home = () => {
    return (
        <div>
            <h2>Welcome to the Placement Management Portal!</h2>
            <Link to="/profile">Go to Profile</Link>
        </div>
    );
};

export default Home;
