import React from 'react';
import clsx from 'clsx';
import styles from './HomepageFeatures.module.css';

const FeatureList = [
  {
    title: 'Spec-Driven Development',
    // Svg: require('../../static/img/logo.svg').default,
    description: (
      <>
        Learn how to apply specification-driven development principles to AI systems
        for better quality, reproducibility, and maintainability.
      </>
    ),
  },
  {
    title: 'Four-Phase Approach',
    // Svg: require('../../static/img/logo.svg').default, // You can replace with appropriate SVG
    description: (
      <>
        Understand the Research → Foundation → Analysis → Synthesis methodology
        for building robust AI systems.
      </>
    ),
  },
  {
    title: 'Practical Implementation',
    // Svg: require('../../static/img/logo.svg').default, // You can replace with appropriate SVG
    description: (
      <>
        Get hands-on guidance with real-world examples and best practices
        for implementing spec-driven AI systems.
      </>
    ),
  },
];

function Feature({Svg, title, description}) {
  return (
    <div className={clsx('col col--4')}>
      <div className="text--center padding-horiz--md">
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
    </div>
  );
}

export default function HomepageFeatures() {
  return (
    <section className={styles.features}>
      <div className="container">
        <div className="row">
          {FeatureList.map((props, idx) => (
            <Feature key={idx} {...props} />
          ))}
        </div>
      </div>
    </section>
  );
}